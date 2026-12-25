"""Public and protected API routes. All JSON successes wrap data."""
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app import admin as dashboard
from app.config import EVENT_CODES, EVENT_NAMES, settings
from app.db import SessionLocal, engine, get_db
from app.models import Admin, AdminSession, AuditLog
from app.registrations import lookup, register
from app.schemas import (
    AdminLogin, DemoRegistration, JobFairRegistration, Lookup,
    RecruiterRegistration, StatusUpdate, TeamRegistration,
)
from app.security import bearer, client_ip, current_admin, login, rate_limit, require_roles, token_hash

public = APIRouter(prefix="/api")
admin = APIRouter(prefix="/api/admin")
DB = Annotated[Session, Depends(get_db)]
Key = Annotated[str, Header(alias="Idempotency-Key", min_length=16, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")]
ReadAdmin = Annotated[Admin, Depends(current_admin)]
WriteAdmin = Annotated[Admin, Depends(require_roles("super_admin", "organizer"))]


def ok(data, **meta):
    return {"data": data, **({"meta": meta} if meta else {})}


@public.get("/events")
def events():
    limits = {
        "hackathon": (settings.hackathon_min_team_size, settings.hackathon_max_team_size),
        "startup": (settings.startup_min_team_size, settings.startup_max_team_size),
        "job_fair": (1, 1), "job_fair_recruiter": (1, 1),
    }
    return ok([{"code": code, "name": EVENT_NAMES[code],
                "min_team_size": limits[code][0], "max_team_size": limits[code][1],
                "registration_open": code in settings.enabled_events} for code in EVENT_CODES])


def registration_limit(request: Request):
    rate_limit("registration:" + client_ip(request), settings.registration_rate_limit)


@public.post("/registrations", status_code=201, dependencies=[Depends(registration_limit)])
def create_team(body: TeamRegistration, key: Key, db: DB):
    return ok(register(db, key, body))


@public.post("/registrations/job-fair", status_code=201, dependencies=[Depends(registration_limit)])
def create_candidate(body: JobFairRegistration, key: Key, db: DB):
    return ok(register(db, key, body))


@public.post("/registrations/recruiter", status_code=201, dependencies=[Depends(registration_limit)])
def create_recruiter(body: RecruiterRegistration, key: Key, db: DB):
    return ok(register(db, key, body))


@public.post("/registrations/simple", status_code=201, dependencies=[Depends(registration_limit)])
def create_simple(body: DemoRegistration, key: Key, db: DB):
    return ok(register(db, key, body))


@public.post("/registrations/lookup")
def registration_lookup(body: Lookup, request: Request, db: DB):
    rate_limit("lookup:" + client_ip(request), 60)
    return ok(lookup(db, body.registration_id, body.lookup_token))


@public.get("/registrations/{public_id}")
def legacy_lookup(public_id: str, request: Request, db: DB,
                  receipt: Annotated[str | None, Header(alias="X-Registration-Token", max_length=128)] = None):
    rate_limit("lookup:" + client_ip(request), 60)
    return ok(lookup(db, public_id, receipt or ""))


@admin.post("/login")
def admin_login(body: AdminLogin, request: Request, db: DB):
    return ok(login(db, str(body.email), body.password, request))


@admin.post("/logout", status_code=204)
def logout(request: Request, user: ReadAdmin, db: DB):
    db.execute(delete(AdminSession).where(AdminSession.token_hash == token_hash(bearer(request))))
    db.commit()
    return Response(status_code=204)


@admin.get("/me")
def me(user: ReadAdmin):
    return ok({"email": user.email, "role": user.role})


def filters(event: Annotated[str | None, Query(max_length=40)] = None,
            status: Annotated[str | None, Query(max_length=30)] = None,
            q: Annotated[str | None, Query(max_length=100)] = None,
            city: Annotated[str | None, Query(max_length=100)] = None,
            college: Annotated[str | None, Query(max_length=100)] = None):
    return dashboard.conditions(event, status, q, city, college)


Filters = Annotated[list, Depends(filters)]


@admin.get("/registrations")
def admin_list(user: ReadAdmin, db: DB, where: Filters,
               page: Annotated[int, Query(ge=1, le=100000)] = 1,
               page_size: Annotated[int, Query(ge=1, le=100)] = 25):
    return ok(dashboard.list_rows(db, where, page_size, (page - 1) * page_size),
              page=page, page_size=page_size, total=dashboard.count(db, where))


@admin.get("/analytics")
@admin.get("/dashboard-stats")
def stats(user: ReadAdmin, db: DB):
    return ok(dashboard.analytics(db))


@admin.get("/registrations/export")
def export(user: WriteAdmin, db: DB, where: Filters):
    db.add(AuditLog(admin_id=user.id, action="csv_export"))
    db.commit()

    def generate():
        yield dashboard.csv_chunk([], header=True)
        # Own read session; avoid holding the authentication transaction open.
        with SessionLocal() as export_db:
            if engine.dialect.name == "postgresql":
                export_db.connection(execution_options={"isolation_level": "REPEATABLE READ"})
            offset = 0
            while True:
                rows = dashboard.list_rows(export_db, where, 500, offset)
                if not rows:
                    break
                yield dashboard.csv_chunk(rows)
                offset += len(rows)

    return StreamingResponse(generate(), media_type="text/csv",
                             headers={"Content-Disposition": 'attachment; filename="techventure-registrations.csv"'})


@admin.get("/registrations/{key}")
def detail(key: str, user: ReadAdmin, db: DB):
    return ok(dashboard.get_detail(db, key))


@admin.patch("/registrations/{key}")
def update(key: str, body: StatusUpdate, user: WriteAdmin, db: DB):
    return ok(dashboard.change_status(db, key, body.status, body.note, user))
