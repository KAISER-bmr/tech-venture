"""Admin-only registration queries, audit trail and CSV protection."""
import csv
import io
from collections import Counter, defaultdict
from datetime import timedelta

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.config import EVENT_NAMES
from app.errors import APIError
from app.models import (
    Admin, AuditLog, Claim, Participation, Person, Registration,
    Resume, StatusHistory, aware, utcnow,
)
from app.registrations import EVENT_BY_NAME, STATUS_LABEL

STATUS_BY_LABEL = {label: status for status, label in STATUS_LABEL.items()}


def status_value(value: str) -> str:
    return STATUS_BY_LABEL.get(value, value)


def conditions(event=None, status=None, q=None, city=None, college=None):
    filters = []
    if event and event != "All":
        code = EVENT_BY_NAME.get(event, event)
        if code not in EVENT_NAMES:
            raise APIError(422, "invalid_event", "Unrecognized event filter.")
        filters.append(Registration.id.in_(select(Participation.registration_id).where(Participation.event_code == code)))
    if status and status != "All":
        value = status_value(status)
        if value not in STATUS_LABEL:
            raise APIError(422, "invalid_status", "Unrecognized status filter.")
        filters.append(Registration.status == value)
    if q:
        filters.append(or_(
            Registration.code.icontains(q, autoescape=True),
            Registration.name.icontains(q, autoescape=True),
            Registration.email.icontains(q, autoescape=True),
            Registration.phone.icontains(q, autoescape=True),
            Registration.team_name.icontains(q, autoescape=True),
            Registration.id.in_(select(Person.registration_id).where(
                or_(Person.name.icontains(q, autoescape=True),
                    Person.email.icontains(q, autoescape=True),
                    Person.phone.icontains(q, autoescape=True))
            )),
        ))
    if city:
        filters.append(Registration.city.icontains(city, autoescape=True))
    if college:
        filters.append(Registration.college.icontains(college, autoescape=True))
    return filters


def count(db: Session, filters) -> int:
    return db.scalar(select(func.count()).select_from(Registration).where(*filters)) or 0


def detail_text(reg: Registration, event_details: dict) -> str:
    parts = []
    for code, d in event_details.items():
        if code == "hackathon":
            team = reg.team_name or d.get("team_name") or "Not provided"
            size = f" · {reg.team_size} members" if reg.team_size else ""
            parts.append(f"Team: {team}{size}")
        elif code == "startup":
            parts.append("Startup: " + (d.get("startup_name") or reg.team_name or "Not provided")
                         + (" · " + d["stage"] if d.get("stage") else ""))
        elif code == "job_fair":
            parts.append("Organization: " + (d.get("organization_name") or reg.college or "Not provided") if "organization_type" in d else "Skills: " + (d.get("skills") or "Not provided"))
        else:
            parts.append("Organization: " + (d.get("company_name") or reg.college or "Not provided")
                         + (" · Roles: " + d["hiring_roles"] if d.get("hiring_roles") else ""))
    return " | ".join(parts)


def serialize(reg: Registration, event_details: dict) -> dict:
    events = sorted(event_details, key=lambda x: ("startup", "hackathon", "job_fair", "job_fair_recruiter").index(x))
    return {
        "id": reg.id, "code": reg.code, "registration_id": reg.code,
        "kind": reg.kind, "events": events,
        "event": " + ".join(EVENT_NAMES[e] for e in events), "is_combined": len(events) > 1,
        "name": reg.name, "contact_name": reg.name, "team_name": reg.team_name,
        "team_size": reg.team_size, "email": reg.email, "phone": reg.phone,
        "college": reg.college or "", "city": reg.city, "source": reg.source,
        "status": reg.status, "statusLabel": STATUS_LABEL[reg.status],
        "createdAt": aware(reg.created_at), "submitted_at": aware(reg.created_at),
        "details": detail_text(reg, event_details),
    }


def list_rows(db: Session, filters, limit: int = 100, offset: int = 0) -> list[dict]:
    regs = list(db.scalars(select(Registration).where(*filters)
                           .order_by(Registration.created_at.desc(), Registration.id.desc())
                           .limit(limit).offset(offset)))
    if not regs:
        return []
    event_details = defaultdict(dict)
    for event in db.scalars(select(Participation).where(Participation.registration_id.in_([r.id for r in regs]))):
        event_details[event.registration_id][event.event_code] = event.details
    return [serialize(reg, event_details[reg.id]) for reg in regs]


def find(db: Session, key: str, lock: bool = False) -> Registration:
    query = select(Registration).where(or_(Registration.id == key, Registration.code == key.upper()))
    if lock:
        query = query.with_for_update()
    reg = db.scalar(query)
    if not reg:
        raise APIError(404, "not_found", "Registration not found.")
    return reg


def get_detail(db: Session, key: str) -> dict:
    reg = find(db, key)
    events = {p.event_code: p.details for p in db.scalars(select(Participation).where(Participation.registration_id == reg.id))}
    people = list(db.scalars(select(Person).where(Person.registration_id == reg.id)
                             .order_by(Person.is_leader.desc(), Person.id)))
    history = list(db.scalars(select(StatusHistory).where(StatusHistory.registration_id == reg.id)
                              .order_by(StatusHistory.created_at, StatusHistory.id)))
    resume = db.get(Resume, reg.id)
    return {
        **serialize(reg, events),
        "state": reg.state, "country": reg.country, "consented_at": aware(reg.consent_at),
        "members": [{"full_name": p.name, "email": p.email, "phone": p.phone,
                     "organization": p.organization, "organization_type": p.organization_type, "year_or_status": p.year_or_status,
                     "is_leader": p.is_leader} for p in people],
        "startup": events.get("startup"), "hackathon": events.get("hackathon"),
        "job_fair_profile": events.get("job_fair"), "recruiter": events.get("job_fair_recruiter"),
        "resume": {"filename": resume.original_name, "size_bytes": resume.size_bytes, "scan_status": resume.scan_status} if resume else None,
        "history": [{"status": h.status, "note": h.note, "created_at": aware(h.created_at)} for h in history],
    }


def change_status(db: Session, key: str, status: str, note: str | None, admin: Admin) -> dict:
    reg = find(db, key, lock=True)
    new_status = status_value(status)
    old_status = reg.status
    if old_status in {"rejected", "cancelled"} and new_status != old_status:
        raise APIError(409, "final_status", "Rejected and cancelled registrations cannot be reopened.")
    if old_status == new_status:
        return get_detail(db, key)
    reg.status = new_status
    reg.updated_at = utcnow()
    db.add(StatusHistory(registration_id=reg.id, admin_id=admin.id, status=new_status, note=note))
    db.add(AuditLog(admin_id=admin.id, action="status_change", registration_id=reg.id,
                    changes={"from": old_status, "to": new_status}))
    if new_status in {"rejected", "cancelled"}:
        db.execute(delete(Claim).where(Claim.registration_id == reg.id))
    db.commit()
    return get_detail(db, key)


def analytics(db: Session) -> dict:
    statuses = {s: 0 for s in STATUS_LABEL}
    statuses.update(dict(db.execute(select(Registration.status, func.count()).group_by(Registration.status)).all()))
    events = {code: 0 for code in EVENT_NAMES}
    events.update(dict(db.execute(select(Participation.event_code, func.count()).group_by(Participation.event_code)).all()))
    combined = select(Participation.registration_id).where(
        Participation.event_code.in_(["startup", "hackathon"])
    ).group_by(Participation.registration_id).having(func.count() == 2)
    cutoff = utcnow() - timedelta(days=30)
    daily = Counter(aware(t).date().isoformat() for t in db.scalars(select(Registration.created_at).where(Registration.created_at >= cutoff)))
    cities = db.execute(select(Registration.city, func.count()).where(Registration.city.is_not(None))
                        .group_by(Registration.city).order_by(func.count().desc()).limit(10))
    return {
        "total_registrations": sum(statuses.values()), "by_status": statuses, "by_event": events,
        "combined_startup_and_hackathon": db.scalar(select(func.count()).select_from(combined.subquery())),
        "total_teams": db.scalar(
            select(func.count()).select_from(Registration).where(
                Registration.kind == "team",
                Registration.team_size >= 2,
            )
        ),
        "team_participants": db.scalar(
            select(func.count()).select_from(Person).join(Registration).where(
                Registration.kind == "team",
                Registration.team_size >= 2,
            )
        ),
        "job_fair_participants": events["job_fair"], "recruiters": events["job_fair_recruiter"],
        "top_cities": [{"city": city, "count": n} for city, n in cities],
        "last_30_days": [{"date": day, "count": n} for day, n in sorted(daily.items())],
    }


CSV_COLUMNS = ("registration_id", "event", "name", "email", "phone", "college", "city",
               "team_name", "team_size", "status", "submitted_at", "source", "details")


def csv_safe(value) -> str:
    if value is None:
        return ""
    text = str(value)
    # Excel/Sheets may evaluate strings that start with a formula marker,
    # including strings prefixed with whitespace/control characters.
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")) else text


def csv_chunk(rows: list[dict], header: bool = False) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    if header:
        writer.writerow(CSV_COLUMNS)
    else:
        writer.writerows([csv_safe(row.get(col)) for col in CSV_COLUMNS] for row in rows)
    return buffer.getvalue()
