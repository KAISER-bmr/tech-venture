import hashlib, secrets
from datetime import datetime, timezone
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from . import models as m, storage
from .config import settings
from .errors import ApiError
from .ids import next_public_id
from .schemas import JobFairIn, TeamIn

def summary(db: Session, rid: int, with_token: bool = False) -> dict:
    r = db.get(m.Registration, rid)
    codes = db.scalars(select(m.Event.code).join(m.Participation).where(
        m.Participation.registration_id == rid).order_by(m.Event.id)).all()
    return {"registration_id": r.public_id, "kind": r.kind, "status": r.status,
            "events": list(codes), "submitted_at": r.created_at,
            **({"status_token": r.lookup_token} if with_token else {})}

def register(db: Session, key: str, p: TeamIn | JobFairIn) -> dict:
    """Idempotent: the same key and body returns the original registration, never a second one."""
    h = hashlib.sha256(p.model_dump_json().encode()).hexdigest()
    row = db.get(m.IdempotencyKey, key)
    if row:
        if row.request_hash != h:
            raise ApiError(422, "idempotency_key_reused", "This Idempotency-Key was used with different data.")
        return summary(db, row.registration_id, True)
    docs = _docs(db, p)
    db.rollback()  # end the read-only transaction; the write below gets a fresh one
    try:
        with db.begin():  # all-or-nothing
            rid = _create(db, key, h, p, docs)
    except IntegrityError:
        row = db.get(m.IdempotencyKey, key)  # lost a race with the same key, or a real conflict
        if row and row.request_hash == h:
            return summary(db, row.registration_id, True)
        raise ApiError(409, "already_registered",
                       "Someone in this registration is already registered for one of these events.")
    return summary(db, rid, True)

def _docs(db: Session, p) -> list[tuple[str, str, int]]:
    if isinstance(p, JobFairIn) and storage.enabled() and not p.resume_key:
        raise ApiError(422, "resume_required", "Please upload your resume (PDF).")
    out, now = [], datetime.now(timezone.utc)
    for kind, k in (("resume", getattr(p, "resume_key", None)), ("pitch_deck", getattr(p, "pitch_deck_key", None))):
        if not k: continue
        up = db.scalar(select(m.Upload).where(m.Upload.s3_key == k))  # only keys we issued, once, before they expire
        if not up or up.kind != kind or up.state != "issued" or up.expires_at < now:
            raise ApiError(422, "upload_invalid", "This upload is not valid or was already used. Please upload the file again.")
        out.append((kind, *storage.verify_and_copy(k, kind)))
    return out

def _create(db: Session, key: str, h: str, p: TeamIn | JobFairIn, docs: list) -> int:
    team = isinstance(p, TeamIn)
    codes = list(p.events) if team else ["job_fair"]
    evs = {e.code: e for e in db.scalars(select(m.Event).where(m.Event.code.in_(codes)))}
    t = datetime.now(timezone.utc)
    for e in evs.values():
        if e.registration_state != "open" or (e.opens_at and t < e.opens_at) or (e.closes_at and t > e.closes_at):
            raise ApiError(403, "registration_closed", f"Registration for {e.name} is not open.")
    people = [p.leader, *p.members] if team else []
    if team:
        lo, hi = max(e.min_team_size for e in evs.values()), min(e.max_team_size for e in evs.values())
        if not lo <= len(people) <= hi:
            raise ApiError(422, "invalid_team_size", f"Team size must be between {lo} and {hi}.",
                           {"min": lo, "max": hi, "got": len(people)})
    # The ID comes last: its counter row stays locked until commit, so keep earlier work out of the way.
    reg = m.Registration(public_id=next_public_id(db, "SH" if team else "JF", settings.event_year),
                         lookup_token=secrets.token_urlsafe(16), kind="team" if team else "job_fair", city=p.city, state=p.state,
                         country=p.country, college=p.college, consented_at=t)
    db.add(reg); db.flush()
    db.add_all(m.Participation(registration_id=reg.id, event_id=e.id) for e in evs.values())
    if team:
        db.add(m.Team(registration_id=reg.id, name=p.team_name)); db.flush()
        db.add_all(m.TeamMember(registration_id=reg.id, full_name=x.full_name, email=x.email,
                                phone=x.phone, organization=x.organization or p.college,
                                year_or_status=x.year_or_status, is_leader=x is p.leader) for x in people)
        if p.startup: db.add(m.StartupDetails(registration_id=reg.id, **p.startup.model_dump()))
        if p.hackathon: db.add(m.HackathonDetails(registration_id=reg.id, **p.hackathon.model_dump()))
    else:
        db.add(m.JobFairProfile(registration_id=reg.id, **p.model_dump(
            exclude={"city", "state", "country", "college", "consent", "resume_key"})))
        people = [p]
    db.add_all(m.Claim(registration_id=reg.id, event_id=e.id, email=x.email, phone=x.phone)
               for e in evs.values() for x in people)
    db.add_all(m.Document(registration_id=reg.id, kind=k, s3_key=f, size_bytes=n) for k, f, n in docs)
    db.add(m.StatusHistory(registration_id=reg.id, status="submitted"))
    db.add(m.Outbox(topic="registration.created", payload={"registration_id": reg.public_id}))
    for _k, final, _n in docs:  # atomic single use: only one registration can flip issued -> attached
        used = db.execute(update(m.Upload).where(m.Upload.s3_key == final.replace("documents/", "pending/", 1),
                                                 m.Upload.state == "issued").values(state="attached"))
        if used.rowcount != 1: raise ApiError(422, "upload_invalid", "This upload was already used. Please upload the file again.")
    db.add(m.IdempotencyKey(key=key, request_hash=h, registration_id=reg.id))
    db.flush()  # constraint violations surface here, inside the transaction
    return reg.id
