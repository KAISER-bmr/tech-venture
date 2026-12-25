"""Convert validated inputs into a common model and commit atomically."""
import hashlib
import hmac
import json
import re
import secrets
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import EVENT_NAMES, PREFIXES, settings
from app.errors import APIError
from app.models import (
    Claim, EmailJob, Idempotency, Participation, Person, Registration,
    Resume, StatusHistory, aware, utcnow,
)
from app.schemas import DemoRegistration, JobFairRegistration, RecruiterRegistration, TeamRegistration
from app.security import receipt_token
from app.website_schemas import WebsiteHackathon, WebsiteStartup, WebsiteJobFair
from app.resumes import ResumeUpload, store_resume

EVENT_BY_NAME = {name: code for code, name in EVENT_NAMES.items()}
STATUS_LABEL = {"submitted": "Submitted", "under_review": "Under review",
                "approved": "Approved", "rejected": "Rejected", "cancelled": "Cancelled"}
PAYLOAD = DemoRegistration | TeamRegistration | JobFairRegistration | RecruiterRegistration | WebsiteHackathon | WebsiteStartup | WebsiteJobFair


@dataclass
class Prepared:
    registration: dict
    event_details: dict[str, dict]
    people: list[dict]


def check_team_size(event: str, size: int):
    if event == "hackathon":
        low, high = settings.hackathon_min_team_size, settings.hackathon_max_team_size
    else:
        low, high = settings.startup_min_team_size, settings.startup_max_team_size
    if not low <= size <= high:
        raise APIError(422, "invalid_team_size",
                       f"{EVENT_NAMES[event]} team size must be between {low} and {high}.")


def prepare_website(payload: WebsiteHackathon | WebsiteStartup | WebsiteJobFair) -> Prepared:
    if isinstance(payload, WebsiteHackathon):
        event = "hackathon"
        participants = [payload.leader, *payload.members]
        team_name = payload.team_name
        details = {"team_name": team_name, "team_size": len(participants)}
    elif isinstance(payload, WebsiteStartup):
        event = "startup"
        participants = [payload.participant, *payload.members]
        team_name = payload.team_name
        details = {"mode": payload.mode, "startup_name": payload.startup_name,
                   "description": payload.startup_description}
    else:
        event = "job_fair"
        participants = [payload.participant]
        team_name = None
        details = {"organization_type": payload.participant.organization_type,
                   "organization_name": payload.participant.organization_name}

    people = [
        {"name": person.full_name, "email": str(person.email),
         "phone": person.phone, "organization": person.organization_name,
         "organization_type": person.organization_type, "is_leader": index == 0}
        for index, person in enumerate(participants)
    ]
    contact = people[0]
    reg = {"kind": "job_fair" if event == "job_fair" else "team",
           "name": contact["name"], "email": contact["email"], "phone": contact["phone"],
           "college": contact["organization"], "team_name": team_name,
           "team_size": None if event == "job_fair" else len(people), "source": "full"}
    return Prepared(reg, {event: details}, people)


def prepare(payload: PAYLOAD) -> Prepared:
    if isinstance(payload, (WebsiteHackathon, WebsiteStartup, WebsiteJobFair)):
        return prepare_website(payload)

    if isinstance(payload, DemoRegistration):
        # The demo only captures interest and does not collect a full team roster.
        # Organizers must explicitly enable this contract.
        if not settings.allow_simple_registrations:
            raise APIError(403, "simple_registration_disabled",
                           "Please use the full event registration form.")
        code = EVENT_BY_NAME[payload.event]
        contact = {"name": payload.name, "email": str(payload.email), "phone": payload.phone,
                   "organization": payload.college or None, "is_leader": True}
        size = None
        if code in {"hackathon", "startup"} and payload.extra and code == "hackathon":
            match = re.fullmatch(r"(\d{1,2})(?:\s+members?)?", payload.extra, re.IGNORECASE)
            if not match:
                raise APIError(422, "invalid_team_size", "Enter a numeric hackathon team size.")
            size = int(match.group(1))
            check_team_size(code, size)
        details = {
            "hackathon": {"team_name": payload.team, "team_size": size},
            "startup": {"startup_name": payload.team, "stage": payload.extra},
            "job_fair": {"skills": payload.team, "preferred_roles": payload.extra},
            "job_fair_recruiter": {"company_name": payload.team or payload.college, "hiring_roles": payload.extra},
        }[code]
        registration = {"kind": "team" if code in {"hackathon", "startup"} else code,
                        "name": contact["name"], "email": contact["email"], "phone": contact["phone"],
                        "college": payload.college or None, "team_name": payload.team or None
                        if code in {"hackathon", "startup"} else None,
                        "team_size": size, "source": "simple"}
        return Prepared(registration, {code: details}, [contact])

    if isinstance(payload, TeamRegistration):
        people = [
            {"name": p.full_name, "email": str(p.email), "phone": p.phone,
             "organization": p.organization or payload.college,
             "year_or_status": p.year_or_status, "is_leader": i == 0}
            for i, p in enumerate([payload.leader, *payload.members])
        ]
        for code in payload.events:
            check_team_size(code, len(people))
        details = {code: getattr(payload, code).model_dump(mode="json") for code in payload.events}
        registration = {"kind": "team", "name": payload.leader.full_name, "email": str(payload.leader.email),
                        "phone": payload.leader.phone, "college": payload.college, "city": payload.city,
                        "state": payload.state, "country": payload.country, "team_name": payload.team_name,
                        "team_size": len(people), "source": "full"}
        return Prepared(registration, details, people)

    if isinstance(payload, JobFairRegistration):
        registration = {"kind": "job_fair", "name": payload.full_name, "email": str(payload.email),
                        "phone": payload.phone, "college": payload.college, "city": payload.city,
                        "state": payload.state, "country": payload.country, "source": "full"}
        details = payload.model_dump(mode="json", exclude={"full_name", "email", "phone", "city",
                                                            "college", "state", "country", "consent"})
        contact = {"name": payload.full_name, "email": str(payload.email), "phone": payload.phone,
                   "organization": payload.college, "is_leader": True}
        return Prepared(registration, {"job_fair": details}, [contact])

    registration = {"kind": "job_fair_recruiter", "name": payload.full_name, "email": str(payload.email),
                    "phone": payload.phone, "college": payload.organization or payload.company_name,
                    "source": "full"}
    details = payload.model_dump(mode="json", exclude={"full_name", "email", "phone", "consent"})
    contact = {"name": payload.full_name, "email": str(payload.email), "phone": payload.phone,
               "organization": payload.company_name, "is_leader": True}
    return Prepared(registration, {"job_fair_recruiter": details}, [contact])


def make_code(events: list[str]) -> str:
    prefix = "SH" if len(events) > 1 else PREFIXES[events[0]]
    # 80 bits of randomness; database uniqueness is the final authority.
    return f"TV{settings.event_year % 100:02d}-{prefix}-{secrets.token_hex(10).upper()}"


def event_codes(db: Session, rid: str) -> list[str]:
    codes = list(db.scalars(select(Participation.event_code).where(Participation.registration_id == rid)))
    return sorted(codes, key=lambda code: ("startup", "hackathon", "job_fair", "job_fair_recruiter").index(code))


def summary(db: Session, registration: Registration, include_receipt: bool = False) -> dict[str, Any]:
    events = event_codes(db, registration.id)
    data = {"registration_id": registration.code, "code": registration.code,
            "id": registration.id, "kind": registration.kind, "events": events,
            "event": " + ".join(EVENT_NAMES[code] for code in events),
            "status": registration.status, "statusLabel": STATUS_LABEL[registration.status],
            "submitted_at": aware(registration.created_at), "createdAt": aware(registration.created_at)}
    if include_receipt:
        data["resume_received"] = db.get(Resume, registration.id) is not None
        data["lookup_token"] = receipt_token(registration.id)
    else:
        data.pop("id")
    return data


def existing_response(db: Session, key: str, digest: str):
    row = db.get(Idempotency, key)
    if row is None:
        return None
    if not hmac.compare_digest(row.request_hash, digest):
        raise APIError(422, "idempotency_key_reused",
                       "This Idempotency-Key was used with a different request.")
    return summary(db, db.get(Registration, row.registration_id), include_receipt=True)


def register(db: Session, key: str, payload: PAYLOAD, resume: ResumeUpload | None = None) -> dict:
    # Normalize and hash on the server. Changing the endpoint changes the digest.
    canonical = json.dumps(payload.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    attachment = "" if resume is None else json.dumps(
        {"name": resume.original_name, "sha256": resume.sha256}, sort_keys=True)
    digest = hashlib.sha256((type(payload).__name__ + ":" + canonical + attachment).encode()).hexdigest()
    existing = existing_response(db, key, digest)
    if existing is not None:
        return existing
    db.rollback()
    if resume is not None and (not isinstance(payload, WebsiteJobFair) or settings.resume_backend == "disabled"):
        raise APIError(503, "resume_upload_unavailable", "Resume upload is currently unavailable.")
    data = prepare(payload)
    events = sorted(data.event_details)
    if any(code not in settings.enabled_events for code in events):
        raise APIError(403, "registration_closed", "Registration is not open for the selected event.")

    try:
        with db.begin():
            registration = Registration(**data.registration, code=make_code(events),
                                        consent_at=utcnow(), status="submitted")
            db.add(registration)
            db.flush()
            rid = registration.id
            db.add_all(Participation(registration_id=rid, event_code=code,
                                     details=data.event_details[code]) for code in events)
            db.add_all(Person(registration_id=rid, **person) for person in data.people)
            for code in events:
                for person in sorted(data.people, key=lambda p: (p["email"], p["phone"])):
                    db.add(Claim(registration_id=rid, event_code=code,
                                 email=person["email"], phone=person["phone"]))
            db.add(StatusHistory(registration_id=rid, status="submitted"))
            db.add(Idempotency(key=key, request_hash=digest, registration_id=rid))
            if settings.email_mode == "ses":
                db.add(EmailJob(registration_id=rid))
            if resume is not None:
                storage_key = f"quarantine/resumes/{rid}.pdf"
                db.add(Resume(registration_id=rid, storage_backend=settings.resume_backend,
                              storage_key=storage_key, original_name=resume.original_name,
                              size_bytes=resume.size_bytes, sha256=resume.sha256))
            db.flush()
            # Constraints checked before any object write; transaction rolls
            # back if storage fails. A process crash/ambiguous commit can leave
            # an orphan object, so deployment must reconcile quarantine storage.
            if resume is not None:
                store_resume(storage_key, resume)
    except IntegrityError:
        # A concurrent request may have committed the same key first.
        db.rollback()
        replay = existing_response(db, key, digest)
        if replay is not None:
            return replay
        # Distinguish a duplicate claim from a genuine unexpected DB failure.
        from sqlalchemy import or_
        for person in data.people:
            claim = db.scalar(select(Claim.id).where(
                Claim.event_code.in_(events),
                or_(Claim.email == person["email"], Claim.phone == person["phone"]),
            ).limit(1))
            if claim:
                raise APIError(409, "already_registered",
                               "A participant is already registered for a selected event.")
        raise
    return summary(db, registration, include_receipt=True)


def lookup(db: Session, code: str, token: str) -> dict:
    registration = db.scalar(select(Registration).where(Registration.code == code.upper()))
    if not registration or not hmac.compare_digest(receipt_token(registration.id), token):
        raise APIError(404, "not_found", "Registration not found or receipt token is invalid.")
    return summary(db, registration)
