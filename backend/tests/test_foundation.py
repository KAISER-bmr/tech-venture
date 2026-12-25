from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from app.db import SessionLocal
from app.ids import next_public_id
from app.main import app
from app import models as m

client = TestClient(app)

def team(db, public_id="T1"):
    r = m.Registration(public_id=public_id, lookup_token=public_id + "-tok", kind="team", city="c", state="s", country="IN",
                       college="x", consented_at=datetime.now(timezone.utc))
    db.add(r); db.flush()
    db.add(m.Team(registration_id=r.id, name="n")); db.flush()
    return r.id

def member(rid, n, **kw):
    return m.TeamMember(registration_id=rid, full_name="a", email=f"{n}@x.in",
                        phone=f"+9190000000{n:02}", organization="o", year_or_status="3", **kw)

def test_health_and_seeded_events():
    assert client.get("/health/ready").status_code == 200
    assert [(e["code"], e["min_team_size"], e["max_team_size"])
            for e in client.get("/api/events").json()["data"]] == [
        ("startup", 1, 4), ("hackathon", 2, 5), ("job_fair", 1, 1)]

def test_ids_are_unique_under_concurrency():
    def make(_):
        with SessionLocal.begin() as db:
            return next_public_id(db, "SH", 2027)
    with ThreadPoolExecutor(12) as pool:
        ids = list(pool.map(make, range(60)))
    assert sorted(ids) == [f"TV-SH-2027-{i:05d}" for i in range(1, 61)]

def test_rollback_leaves_nothing_behind():
    with pytest.raises(RuntimeError), SessionLocal.begin() as db:
        team(db, next_public_id(db, "SH", 2027))
        raise RuntimeError
    with SessionLocal.begin() as db:
        assert db.scalar(select(m.Registration)) is None
        assert next_public_id(db, "SH", 2027).endswith("00001")

@pytest.mark.parametrize("rows", [
    lambda r: [member(r, 1), member(r, 1)],
    lambda r: [member(r, 1, is_leader=True), member(r, 2, is_leader=True)]])
def test_member_constraints(rows):
    with pytest.raises(IntegrityError), SessionLocal.begin() as db:
        db.add_all(rows(team(db)))

def test_one_team_per_person_per_event():
    with pytest.raises(IntegrityError), SessionLocal.begin() as db:
        ev = db.scalar(select(m.Event.id).where(m.Event.code == "hackathon"))
        for pid, phone in (("A", "+911"), ("B", "+912")):
            db.add(m.Claim(registration_id=team(db, pid), event_id=ev, email="a@x.in", phone=phone))
            db.flush()
