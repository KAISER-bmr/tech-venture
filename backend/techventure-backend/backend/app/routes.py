import csv, io, json
from datetime import datetime, timedelta, timezone
from typing import Literal
from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from . import queries, service, storage
from .auth import login, require, token_hash, _bearer
from .ratelimit import client_ip, limiter
from .db import SessionLocal, get_db
from .errors import ApiError
from .models import AdminSession, AuditLog, Claim, Document, Event, Registration, StatusHistory, Upload
from .schemas import EventPatch, JobFairIn, LoginIn, PresignIn, StatusIn, TeamIn

ok = lambda data, **meta: {"data": data, **({"meta": meta} if meta else {})}
Key = Header(alias="Idempotency-Key", min_length=16, max_length=64)
public, admin = APIRouter(prefix="/api"), APIRouter(prefix="/api/admin")

def _event(e: Event) -> dict:
    t = datetime.now(timezone.utc)
    is_open = e.registration_state == "open" and (not e.opens_at or t >= e.opens_at) and (not e.closes_at or t <= e.closes_at)
    return {"code": e.code, "name": e.name, "min_team_size": e.min_team_size, "max_team_size": e.max_team_size,
            "registration_state": e.registration_state, "opens_at": e.opens_at, "closes_at": e.closes_at,
            "registration_open": is_open}

@public.get("/events")
def events(db: Session = Depends(get_db)):
    return ok([_event(e) for e in db.scalars(select(Event).order_by(Event.id))])

REG = [Depends(limiter("register", "rate_register_per_min"))]

@public.post("/registrations", status_code=201, dependencies=REG)
def register_team(body: TeamIn, key: str = Key, db: Session = Depends(get_db)):
    return ok(service.register(db, key, body))

@public.post("/registrations/job-fair", status_code=201, dependencies=REG)
def register_job_fair(body: JobFairIn, key: str = Key, db: Session = Depends(get_db)):
    return ok(service.register(db, key, body))

@public.post("/uploads/presign", dependencies=[Depends(limiter("presign", "rate_presign_per_min"))])
def presign(body: PresignIn, db: Session = Depends(get_db)):
    d = storage.presign_upload(body.kind)
    db.add(Upload(s3_key=d["key"], kind=body.kind, expires_at=datetime.now(timezone.utc) + timedelta(minutes=30)))
    db.commit()
    return ok(d)  # browser POSTs the PDF to S3, then sends the returned `key` with the form

@public.get("/registrations/{token}")
def registration_status(token: str, db: Session = Depends(get_db)):
    r = db.scalar(select(Registration.id).where(Registration.lookup_token == token))
    if not r: raise ApiError(404, "not_found", "Registration not found.")
    return ok(service.summary(db, r))  # only the secret token (returned at registration) works; the readable ID does not

@admin.post("/login", dependencies=[Depends(limiter("login", "rate_login_per_min"))])
def admin_login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    tok, exp, role = login(db, body.email, body.password, client_ip(request))
    return ok({"access_token": tok, "token_type": "bearer", "expires_at": exp, "role": role})

@admin.post("/logout", status_code=204)
def admin_logout(request: Request, _=Depends(require("super_admin", "organizer", "viewer")), db: Session = Depends(get_db)):
    db.execute(delete(AdminSession).where(AdminSession.token_hash == token_hash(_bearer(request)))); db.commit()

def filters(event: Literal["startup", "hackathon", "job_fair"] | None = None,
            status: Literal["submitted", "under_review", "approved", "rejected", "cancelled"] | None = None,
            q: str | None = Query(None, max_length=100), city: str | None = Query(None, max_length=100),
            college: str | None = Query(None, max_length=100)):
    return queries.where_clauses(event, status, q, city, college)

ANY = ("super_admin", "organizer", "viewer")

@admin.get("/registrations")
def list_registrations(where=Depends(filters), page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100),
                       _=Depends(require(*ANY)), db: Session = Depends(get_db)):
    return ok(queries.rows(db, where, page_size, (page - 1) * page_size),
              page=page, page_size=page_size, total=queries.count(db, where))

COLS = ["registration_id", "kind", "events", "name", "contact_name", "email", "phone", "city", "college", "status", "submitted_at"]
def _safe(v):  # stop spreadsheet formula injection from user-supplied text
    s = ", ".join(v) if isinstance(v, list) else str(v)
    return "'" + s if s[:1] in "=+-@\t\r" else s

@admin.get("/registrations/export")
def export_csv(where=Depends(filters), a=Depends(require("super_admin", "organizer")), db: Session = Depends(get_db)):
    db.add(AuditLog(admin_id=a.id, action="export_csv")); db.commit()
    def stream():
        buf = io.StringIO(); w = csv.writer(buf)
        w.writerow(COLS); yield buf.getvalue()
        with SessionLocal() as s:  # own session: the request's one may be closed by now
            for off in range(0, 100_000, 500):
                chunk = queries.rows(s, where, 500, off)
                if not chunk: break
                buf.seek(0); buf.truncate()
                w.writerows([_safe(r[c]) for c in COLS] for r in chunk); yield buf.getvalue()
    return StreamingResponse(stream(), media_type="text/csv",
                             headers={"Content-Disposition": 'attachment; filename="registrations.csv"'})

@admin.get("/registrations/{public_id}")
def get_registration(public_id: str, _=Depends(require(*ANY)), db: Session = Depends(get_db)):
    d = queries.detail(db, public_id)
    if not d: raise ApiError(404, "not_found", "Registration not found.")
    return ok(d)

@admin.get("/registrations/{public_id}/documents/{kind}")
def download_document(public_id: str, kind: Literal["resume", "pitch_deck"], a=Depends(require(*ANY)), db: Session = Depends(get_db)):
    row = db.execute(select(Document.s3_key, Registration.id).join(Registration, Registration.id == Document.registration_id)
                     .where(Registration.public_id == public_id, Document.kind == kind)).first()
    if not row: raise ApiError(404, "not_found", "No such document.")
    db.add(AuditLog(admin_id=a.id, action=f"download_{kind}", registration_id=row[1])); db.commit()
    return ok({"url": storage.download_url(row[0]), "expires_in": 300})

@admin.patch("/registrations/{public_id}")
def update_status(public_id: str, body: StatusIn, a=Depends(require("super_admin", "organizer")), db: Session = Depends(get_db)):
    r = db.scalar(select(Registration).where(Registration.public_id == public_id).with_for_update())
    if not r: raise ApiError(404, "not_found", "Registration not found.")
    if r.status in ("rejected", "cancelled"):
        raise ApiError(409, "final_status", f"A {r.status} registration cannot be changed.")
    old, r.status = r.status, body.status
    db.add(StatusHistory(registration_id=r.id, status=body.status, admin_id=a.id, note=body.note))
    db.add(AuditLog(admin_id=a.id, action="status_change", registration_id=r.id, changes={"from": old, "to": body.status}))
    if body.status in ("rejected", "cancelled"):  # frees people to register again
        db.execute(delete(Claim).where(Claim.registration_id == r.id))
    db.commit()
    return ok({"registration_id": r.public_id, "status": r.status})

@admin.patch("/events/{code}")
def update_event(code: Literal["startup", "hackathon", "job_fair"], body: EventPatch,
                 a=Depends(require("super_admin", "organizer")), db: Session = Depends(get_db)):
    e = db.scalar(select(Event).where(Event.code == code).with_for_update())
    changes = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None or k in ("opens_at", "closes_at")}
    for k, v in changes.items(): setattr(e, k, v)
    if e.max_team_size < e.min_team_size:
        db.rollback(); raise ApiError(422, "invalid_team_size", "Maximum team size must not be below the minimum.")
    db.add(AuditLog(admin_id=a.id, action="event_update", changes={"event": code, **json.loads(json.dumps(changes, default=str))}))
    db.commit()
    return ok(_event(e))

@admin.get("/analytics")
def get_analytics(_=Depends(require(*ANY)), db: Session = Depends(get_db)):
    return ok(queries.analytics(db))
