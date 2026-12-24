from collections import defaultdict
from datetime import datetime, timedelta, timezone
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from .models import (Document, Event, HackathonDetails as HD, JobFairProfile as JP, Participation as Pa, Registration as R,
                     StartupDetails as SD, StatusHistory, Team, TeamMember as TM)

def _like(col, pat): return col.ilike(pat, escape="\\")
def _esc(s): return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

def where_clauses(event=None, status=None, q=None, city=None, college=None) -> list:
    c = []
    if event: c.append(R.id.in_(select(Pa.registration_id).join(Event, Event.id == Pa.event_id).where(Event.code == event)))
    if status: c.append(R.status == status)
    if city: c.append(_like(R.city, _esc(city)))
    if college: c.append(_like(R.college, f"%{_esc(college)}%"))
    if q:
        p = f"%{_esc(q)}%"
        c.append(or_(_like(R.public_id, p),
            R.id.in_(select(Team.registration_id).where(_like(Team.name, p))),
            R.id.in_(select(TM.registration_id).where(or_(_like(TM.full_name, p), _like(TM.email, p), _like(TM.phone, p)))),
            R.id.in_(select(JP.registration_id).where(or_(_like(JP.full_name, p), _like(JP.email, p), _like(JP.phone, p))))))
    return c

def count(db: Session, where: list) -> int:
    return db.scalar(select(func.count()).select_from(R).where(*where))

def rows(db: Session, where: list, limit: int, offset: int) -> list[dict]:
    regs = db.scalars(select(R).where(*where).order_by(R.created_at.desc(), R.id.desc()).limit(limit).offset(offset)).all()
    ids = [r.id for r in regs]
    ev = defaultdict(list)
    for rid, code in db.execute(select(Pa.registration_id, Event.code).join(Event, Event.id == Pa.event_id)
                                .where(Pa.registration_id.in_(ids)).order_by(Event.id)):
        ev[rid].append(code)
    team = dict(db.execute(select(Team.registration_id, Team.name).where(Team.registration_id.in_(ids))).all())
    who = {x.registration_id: x for x in db.scalars(select(TM).where(TM.registration_id.in_(ids), TM.is_leader))}
    who.update({x.registration_id: x for x in db.scalars(select(JP).where(JP.registration_id.in_(ids)))})
    return [{"registration_id": r.public_id, "kind": r.kind, "events": ev[r.id], "is_combined": len(ev[r.id]) > 1,
             "name": team.get(r.id) or who[r.id].full_name, "contact_name": who[r.id].full_name,
             "email": who[r.id].email, "phone": who[r.id].phone, "city": r.city, "college": r.college,
             "status": r.status, "submitted_at": r.created_at} for r in regs]

def _d(o): return {c.name: getattr(o, c.name) for c in o.__table__.columns} if o else None

def detail(db: Session, public_id: str) -> dict | None:
    r = db.scalar(select(R).where(R.public_id == public_id))
    if not r: return None
    one = lambda M: db.get(M, r.id)
    return {**rows(db, [R.id == r.id], 1, 0)[0], "state": r.state, "country": r.country,
            "members": [_d(x) for x in db.scalars(select(TM).where(TM.registration_id == r.id).order_by(TM.is_leader.desc(), TM.id))],
            "startup": _d(one(SD)), "hackathon": _d(one(HD)), "job_fair_profile": _d(one(JP)),
            "documents": [{"kind": d.kind, "size_bytes": d.size_bytes} for d in db.scalars(select(Document).where(Document.registration_id == r.id))],
            "history": [_d(x) for x in db.scalars(select(StatusHistory).where(StatusHistory.registration_id == r.id).order_by(StatusHistory.id))]}

def analytics(db: Session) -> dict:
    grouped = lambda col: {k: v for k, v in db.execute(select(col, func.count()).group_by(col))}
    per_event = dict(db.execute(select(Event.code, func.count(Pa.id)).join(Pa, Pa.event_id == Event.id, isouter=True).group_by(Event.code)).all())
    both = select(Pa.registration_id).join(Event, Event.id == Pa.event_id).where(
        Event.code.in_(["startup", "hackathon"])).group_by(Pa.registration_id).having(func.count() == 2)
    day = func.date(R.created_at).label("day")
    since = datetime.now(timezone.utc) - timedelta(days=30)
    n = lambda M: db.scalar(select(func.count()).select_from(M))
    return {"total_registrations": n(R), "by_event": per_event, "combined_startup_and_hackathon": db.scalar(select(func.count()).select_from(both.subquery())),
            "by_status": grouped(R.status), "total_teams": n(Team), "team_participants": n(TM), "job_fair_participants": n(JP),
            "top_cities": [{"city": c, "count": k} for c, k in db.execute(select(R.city, func.count()).group_by(R.city).order_by(func.count().desc()).limit(10))],
            "last_30_days": [{"date": str(d), "count": k} for d, k in db.execute(select(day, func.count()).where(R.created_at >= since).group_by(day).order_by(day))]}
