import json
from pathlib import Path
import pytest
from sqlalchemy import select, text
from starlette.requests import Request
from app.config import settings
from app.db import SessionLocal
from app.models import AuditLog
from app.ratelimit import client_ip
from safety import UnsafeTestDatabase, assert_safe
from test_api import c, login, post, team

def test_test_database_guard():
    for bad in ["postgresql+psycopg://u:p@localhost/techventure",
                "postgresql+psycopg://u:p@x.ap-south-1.rds.amazonaws.com/x_test",
                "postgresql+psycopg://u:p@prod.example.com/techventure_test"]:
        with pytest.raises(UnsafeTestDatabase): assert_safe(bad)
    assert_safe("postgresql+psycopg://u:p@localhost:5432/techventure_test")

def test_events_default_to_closed():
    with SessionLocal() as db:
        assert "draft" in db.scalar(text("select column_default from information_schema.columns where table_name='events' and column_name='registration_state'"))
    with SessionLocal.begin() as db: db.execute(text("update events set registration_state='draft'"))
    assert not any(e["registration_open"] for e in c.get("/api/events").json()["data"])
    r = post(team())
    assert r.status_code == 403 and r.json()["error"]["code"] == "registration_closed"

def test_organizer_controls_event_state_and_sizes():
    org, viewer = login("organizer"), login("viewer")
    url = "/api/admin/events/hackathon"
    assert c.patch(url, json={"registration_state": "closed"}, headers=viewer).status_code == 403
    assert c.patch(url, json={"registration_state": "closed"}).status_code == 401
    assert c.patch(url, json={"registration_state": "closed"}, headers=org).json()["data"]["registration_open"] is False
    assert post(team()).status_code == 403
    assert c.patch(url, json={"registration_state": "open"}, headers=org).json()["data"]["registration_open"] is True
    assert post(team()).status_code == 201
    assert c.patch(url, json={"min_team_size": 5, "max_team_size": 3}, headers=org).status_code == 422
    assert c.patch(url, json={"closes_at": "2030-01-01T00:00:00"}, headers=org).status_code == 422  # needs a timezone
    assert c.patch(url, json={"closes_at": "2000-01-01T00:00:00+05:30"}, headers=org).json()["data"]["registration_open"] is False
    with SessionLocal() as db:
        assert db.scalar(select(AuditLog.action).where(AuditLog.action == "event_update").limit(1))

def test_status_lookup_needs_the_secret_token():
    d = post(team()).json()["data"]
    assert len(d["status_token"]) >= 20
    assert c.get(f"/api/registrations/{d['status_token']}").json()["data"]["registration_id"] == d["registration_id"]
    assert "status_token" not in c.get(f"/api/registrations/{d['status_token']}").json()["data"]
    assert [c.get(f"/api/registrations/TV-SH-2027-{i:05d}").status_code for i in (1, 2, 3)] == [404] * 3

def test_oversized_bodies_get_413():
    h = {"Idempotency-Key": "k" * 16, "Content-Type": "application/json"}
    big = json.dumps({"x": "a" * (settings.max_body_bytes + 10)})
    r = c.post("/api/registrations", content=big, headers=h)
    assert r.status_code == 413 and r.json()["error"]["code"] == "payload_too_large"
    r = c.post("/api/registrations", content=iter([b"a" * settings.max_body_bytes, b"a" * 10]), headers=h)  # no Content-Length
    assert r.status_code == 413

def test_forwarded_header_cannot_dodge_limits():
    codes = [c.post("/api/admin/login", json={"email": "y@x.in", "password": "x"},
                    headers={"X-Forwarded-For": f"9.9.9.{i}"}).status_code for i in range(7)]
    assert codes == [401] * 5 + [429] * 2

def test_client_ip_trusts_only_our_proxies(monkeypatch):
    req = Request({"type": "http", "headers": [(b"x-forwarded-for", b"1.1.1.1, 2.2.2.2")], "client": ("9.9.9.9", 1)})
    got = {}
    for n in (0, 1, 2, 3):
        monkeypatch.setattr(settings, "trusted_proxy_hops", n); got[n] = client_ip(req)
    assert got == {0: "9.9.9.9", 1: "2.2.2.2", 2: "1.1.1.1", 3: "9.9.9.9"}

def test_short_idempotency_key_rejected():
    assert post(team(), key="short").status_code == 422

def test_login_purges_expired_sessions():
    login("viewer")
    with SessionLocal.begin() as db: db.execute(text("update admin_sessions set expires_at = now() - interval '1 day'"))
    assert c.post("/api/admin/login", json={"email": "viewer@x.in", "password": "correct-horse-1"}).status_code == 200
    with SessionLocal() as db: assert db.scalar(text("select count(*) from admin_sessions where expires_at < now()")) == 0

def test_container_does_not_trust_forwarded_headers():
    assert "--no-proxy-headers" in (Path(__file__).parent.parent / "Dockerfile").read_text()
