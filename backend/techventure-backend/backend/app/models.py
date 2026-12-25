from datetime import datetime
from sqlalchemy import (BigInteger, CheckConstraint as Check, DateTime, ForeignKey, Index,
                        MetaData, String, Text, UniqueConstraint as Unique, func, text)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column as col

class Base(DeclarativeBase):
    metadata = MetaData(naming_convention={
        "pk": "pk_%(table_name)s", "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s", "ix": "ix_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s"})
    type_annotation_map = {datetime: DateTime(timezone=True), dict: JSONB, str: Text}

def fk(target, **kw):
    kw.setdefault("index", True)
    return col(ForeignKey(target, ondelete=kw.pop("ondelete", "CASCADE")), **kw)

def now(**kw):
    return col(server_default=func.now(), **kw)

def reg_pk():  # one-to-one with registrations
    return col(ForeignKey("registrations.id", ondelete="CASCADE"), primary_key=True)

def trgm(name, column):
    return Index(name, column, postgresql_using="gin", postgresql_ops={column: "gin_trgm_ops"})

class Admin(Base):
    __tablename__ = "admins"
    __table_args__ = (Check("role in ('super_admin','organizer','viewer')", "role"),)
    id: Mapped[int] = col(primary_key=True)
    email: Mapped[str] = col(String(254), unique=True)
    password_hash: Mapped[str]
    role: Mapped[str]
    is_active: Mapped[bool] = col(server_default=text("true"))
    created_at: Mapped[datetime] = now()

class AdminSession(Base):
    __tablename__ = "admin_sessions"
    token_hash: Mapped[str] = col(String(64), primary_key=True)
    admin_id: Mapped[int] = fk("admins.id")
    expires_at: Mapped[datetime]

class Event(Base):
    __tablename__ = "events"
    __table_args__ = (Check("min_team_size >= 1 and max_team_size >= min_team_size", "team_size"),
                      Check("registration_state in ('draft','open','closed')", "registration_state"))
    id: Mapped[int] = col(primary_key=True)
    code: Mapped[str] = col(String(20), unique=True)
    name: Mapped[str]
    min_team_size: Mapped[int]
    max_team_size: Mapped[int]
    registration_state: Mapped[str] = col(server_default="draft")  # closed until an organizer opens it
    opens_at: Mapped[datetime | None]
    closes_at: Mapped[datetime | None]

class Registration(Base):
    __tablename__ = "registrations"
    __table_args__ = (
        Check("kind in ('team','job_fair')", "kind"),
        Check("status in ('submitted','under_review','approved','rejected','cancelled')", "status"),
        trgm("ix_registrations_college_trgm", "college"))
    id: Mapped[int] = col(BigInteger, primary_key=True)
    public_id: Mapped[str] = col(String(24), unique=True)
    lookup_token: Mapped[str] = col(String(32), unique=True)  # secret; the only key for the public status lookup
    kind: Mapped[str]
    status: Mapped[str] = col(server_default="submitted", index=True)
    city: Mapped[str] = col(index=True)
    state: Mapped[str]
    country: Mapped[str]
    college: Mapped[str] = col(index=True)
    consented_at: Mapped[datetime]
    created_at: Mapped[datetime] = now(index=True)

class Participation(Base):
    __tablename__ = "event_participations"
    __table_args__ = (Unique("registration_id", "event_id"),)
    id: Mapped[int] = col(primary_key=True)
    registration_id: Mapped[int] = fk("registrations.id", index=False)
    event_id: Mapped[int] = fk("events.id", ondelete="RESTRICT")

class Team(Base):
    __tablename__ = "teams"
    __table_args__ = (trgm("ix_teams_name_trgm", "name"),)
    registration_id: Mapped[int] = reg_pk()
    name: Mapped[str] = col(index=True)

class TeamMember(Base):
    __tablename__ = "team_members"
    __table_args__ = (
        Unique("registration_id", "email"), Unique("registration_id", "phone"),
        Index("uq_team_members_leader", "registration_id", unique=True,
              postgresql_where=text("is_leader")),
        trgm("ix_team_members_name_trgm", "full_name"))
    id: Mapped[int] = col(primary_key=True)
    registration_id: Mapped[int] = fk("teams.registration_id", index=False)
    full_name: Mapped[str]
    email: Mapped[str] = col(String(254), index=True)
    phone: Mapped[str] = col(String(16), index=True)
    organization: Mapped[str]
    year_or_status: Mapped[str]
    is_leader: Mapped[bool] = col(server_default=text("false"))

class Claim(Base):
    """One active team (or job fair entry) per person per event. Delete rows to release."""
    __tablename__ = "participant_claims"
    __table_args__ = (Unique("event_id", "email"), Unique("event_id", "phone"))
    id: Mapped[int] = col(primary_key=True)
    registration_id: Mapped[int] = fk("registrations.id")
    event_id: Mapped[int] = fk("events.id", ondelete="RESTRICT", index=False)
    email: Mapped[str] = col(String(254))
    phone: Mapped[str] = col(String(16))

class StartupDetails(Base):
    __tablename__ = "startup_details"
    registration_id: Mapped[int] = reg_pk()
    startup_name: Mapped[str]
    description: Mapped[str]
    problem: Mapped[str]
    solution: Mapped[str]
    industry: Mapped[str]
    stage: Mapped[str]
    is_operating: Mapped[bool]
    link: Mapped[str | None]

class HackathonDetails(Base):
    __tablename__ = "hackathon_details"
    registration_id: Mapped[int] = reg_pk()
    title: Mapped[str]
    domain: Mapped[str]
    description: Mapped[str]
    solution: Mapped[str]
    tech_stack: Mapped[str]
    experience: Mapped[str | None]
    github_url: Mapped[str | None]
    notes: Mapped[str | None]

class JobFairProfile(Base):
    __tablename__ = "job_fair_profiles"
    __table_args__ = (trgm("ix_job_fair_profiles_name_trgm", "full_name"),)
    registration_id: Mapped[int] = reg_pk()
    full_name: Mapped[str]
    email: Mapped[str] = col(String(254), index=True)
    phone: Mapped[str] = col(String(16), index=True)
    graduation_year: Mapped[int]
    qualification: Mapped[str]
    specialization: Mapped[str]
    employment_status: Mapped[str]
    skills: Mapped[str]
    preferred_roles: Mapped[str]
    experience: Mapped[str | None]
    linkedin_url: Mapped[str]
    portfolio_url: Mapped[str | None]
    employment_type: Mapped[str]

class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (Check("kind in ('resume','pitch_deck')", "kind"),
                      Unique("registration_id", "kind"))
    id: Mapped[int] = col(primary_key=True)
    registration_id: Mapped[int | None] = fk("registrations.id", index=False)
    kind: Mapped[str]
    s3_key: Mapped[str] = col(unique=True)
    size_bytes: Mapped[int]
    sha256: Mapped[str | None] = col(String(64))
    scan_status: Mapped[str] = col(server_default="pending")
    created_at: Mapped[datetime] = now()

class StatusHistory(Base):
    __tablename__ = "status_history"
    id: Mapped[int] = col(primary_key=True)
    registration_id: Mapped[int] = fk("registrations.id")
    status: Mapped[str]
    admin_id: Mapped[int | None] = fk("admins.id", ondelete="RESTRICT")
    note: Mapped[str | None]
    created_at: Mapped[datetime] = now()

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = col(BigInteger, primary_key=True)
    admin_id: Mapped[int] = fk("admins.id", ondelete="RESTRICT")
    action: Mapped[str]
    registration_id: Mapped[int | None] = fk("registrations.id", ondelete="SET NULL")
    changes: Mapped[dict | None]
    created_at: Mapped[datetime] = now(index=True)

class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    key: Mapped[str] = col(String(64), primary_key=True)
    request_hash: Mapped[str] = col(String(64))
    registration_id: Mapped[int] = fk("registrations.id")
    created_at: Mapped[datetime] = now()

class Outbox(Base):
    __tablename__ = "outbox"
    __table_args__ = (Index("ix_outbox_unsent", "id", postgresql_where=text("sent_at is null")),)
    id: Mapped[int] = col(BigInteger, primary_key=True)
    topic: Mapped[str]
    payload: Mapped[dict]
    attempts: Mapped[int] = col(server_default="0")
    created_at: Mapped[datetime] = now()
    sent_at: Mapped[datetime | None]

class IdCounter(Base):
    __tablename__ = "id_counters"
    prefix: Mapped[str] = col(String(8), primary_key=True)
    year: Mapped[int] = col(primary_key=True)
    value: Mapped[int]

class Upload(Base):
    """Every presigned upload we issue. A key works once: issued -> attached."""
    __tablename__ = "uploads"
    __table_args__ = (Check("kind in ('resume','pitch_deck')", "kind"), Check("state in ('issued','attached')", "state"))
    id: Mapped[int] = col(primary_key=True)
    s3_key: Mapped[str] = col(unique=True)
    kind: Mapped[str]
    state: Mapped[str] = col(server_default="issued")
    expires_at: Mapped[datetime]
    created_at: Mapped[datetime] = now()
