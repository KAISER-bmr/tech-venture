from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from app.config import settings
from app.db import SessionLocal
from app.models import Claim, EmailJob, Registration, StatusHistory, AuditLog, RateBucket
from app.worker import send_once


def simple(event="Hackathon", n=1):
    return {"event": event, "name": f"Participant {n}", "email": f"user{n}@example.com",
            "phone": f"987654{n:04d}", "college": "PCU", "team": "Demo Team" if event == "Hackathon" else "Demo",
            "extra": "4" if event == "Hackathon" else "Idea", "consent": True}


def person(n):
    return {"full_name": f"Member {n}", "email": f"member{n}@example.com",
            "phone": f"987123{n:04d}", "year_or_status": "3rd year"}


def team(events=("hackathon",), numbers=(1, 2)):
    body = {"events": list(events), "team_name": "Team Rocket", "college": "PCU",
            "city": "Pune", "state": "Maharashtra", "leader": person(numbers[0]),
            "members": [person(n) for n in numbers[1:]], "consent": True}
    if "hackathon" in events:
        body["hackathon"] = {"title": "Test project", "domain": "AI", "description": "A project",
                             "solution": "A solution", "tech_stack": "Python"}
    if "startup" in events:
        body["startup"] = {"startup_name": "Venture", "description": "A business",
                           "problem": "A problem", "solution": "A solution",
                           "industry": "Education", "stage": "Idea", "is_operating": False}
    return body


def candidate(n=1):
    return {"full_name": "Candidate", "email": f"candidate{n}@example.com", "phone": f"998877{n:04d}",
            "city": "Pune", "state": "Maharashtra", "college": "PCU", "graduation_year": 2027,
            "qualification": "BTech", "specialization": "CS", "employment_status": "student",
            "skills": "Python", "preferred_roles": "Backend developer",
            "linkedin_url": "https://www.linkedin.com/in/example", "employment_type": "full-time",
            "consent": True}


def post(client, body, key=None, path="/api/registrations/simple"):
    return client.post(path, json=body, headers={"Idempotency-Key": key or uuid4().hex})


@pytest.mark.parametrize("event", ["Hackathon", "Startup Conclave", "Job Fair Candidate", "Job Fair Recruiter"])
def test_saved_frontend_forms(client, event):
    result = post(client, simple(event))
    assert result.status_code == 201, result.text
    data = result.json()["data"]
    assert data["event"] == event
    assert data["statusLabel"] == "Submitted"
    assert data["code"].startswith("TV27-")
    assert data["lookup_token"] and "email" not in data
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Registration)) == 1
        assert db.scalar(select(func.count()).select_from(EmailJob)) == 1


def test_full_team_combined_and_candidate(client):
    r = post(client, team(("startup", "hackathon")), path="/api/registrations")
    assert r.status_code == 201, r.text
    assert r.json()["data"]["events"] == ["startup", "hackathon"]
    assert post(client, team(numbers=(5,)), path="/api/registrations").status_code == 422
    assert post(client, candidate(), path="/api/registrations/job-fair").status_code == 201
    recruiter = {"full_name": "Recruiter", "email": "recruiter@example.com", "phone": "9876541234",
                 "company_name": "Example company", "hiring_roles": "Software Engineers", "consent": True}
    assert post(client, recruiter, path="/api/registrations/recruiter").status_code == 201


def test_duplicate_atomic_across_contracts(client):
    payload = team()
    assert post(client, payload, path="/api/registrations").status_code == 201
    other = simple()
    other["email"] = payload["members"][0]["email"].upper()
    other["phone"] = "9999999999"
    assert post(client, other).status_code == 409
    assert post(client, {**other, "event": "Startup Conclave"}).status_code == 201
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Registration)) == 2


def test_idempotency_and_race(client):
    data, key = simple(), uuid4().hex
    first = post(client, data, key)
    second = post(client, data, key)
    assert first.status_code == second.status_code == 201
    assert first.json() == second.json()
    assert post(client, {**data, "name": "Another Person"}, key).status_code == 422
    # New submissions race for the same email/phone. At most one commits.
    another = simple(n=8)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: post(client, another), range(2)))
    assert sorted(r.status_code for r in results) == [201, 409]
    # Concurrent retries with the same key must converge on the same receipt.
    same = simple(n=9)
    retry = uuid4().hex
    with ThreadPoolExecutor(2) as pool:
        result = list(pool.map(lambda _: post(client, same, retry), range(2)))
    assert result[0].status_code == result[1].status_code == 201
    assert result[0].json() == result[1].json()


@pytest.mark.parametrize("changes", [{"consent": False}, {"consent": "true"}, {"email": "private-invalid"},
                                       {"phone": "1"}, {"name": " "}, {"extra": "99"}, {"unknown": 1}])
def test_invalid_fields(client, changes):
    r = post(client, {**simple(), **changes})
    assert r.status_code == 422, r.text
    assert "private-invalid" not in r.text


def test_missing_idempotency(client):
    assert client.post("/api/registrations/simple", json=simple()).status_code == 422


def test_registration_closed_and_simple_switch(client, monkeypatch):
    monkeypatch.setattr(settings, "open_events", "")
    assert post(client, simple()).status_code == 403
    monkeypatch.setattr(settings, "open_events", "hackathon")
    monkeypatch.setattr(settings, "allow_simple_registrations", False)
    assert post(client, simple()).status_code == 403


def test_secure_receipt_status(client):
    registration = post(client, simple()).json()["data"]
    url = "/api/registrations/" + registration["code"]
    assert client.get(url).status_code == 404
    assert client.get(url, headers={"X-Registration-Token": "wrong"}).status_code == 404
    r = client.post("/api/registrations/lookup", json={"registration_id": registration["code"],
                                                      "lookup_token": registration["lookup_token"]})
    assert r.status_code == 200
    assert "email" not in r.json()["data"] and "lookup_token" not in r.json()["data"]
    assert r.headers["cache-control"] == "no-store"


def test_admin_login_role_revocation(client, make_admin):
    assert client.get("/api/admin/registrations").status_code == 401
    viewer = make_admin("viewer")
    organizer = make_admin()
    assert client.get("/api/admin/me", headers=viewer).json()["data"]["role"] == "viewer"
    reg = post(client, simple()).json()["data"]
    url = "/api/admin/registrations/" + reg["code"]
    assert client.get(url, headers=viewer).status_code == 200
    assert client.patch(url, headers=viewer, json={"status": "Approved"}).status_code == 403
    assert client.patch(url, headers=organizer, json={"status": "Approved"}).status_code == 200
    assert client.post("/api/admin/logout", headers=organizer).status_code == 204
    assert client.get("/api/admin/me", headers=organizer).status_code == 401


def test_rate_limiting(client):
    for _ in range(5):
        assert client.post("/api/admin/login", json={"email": "bogus@example.com", "password": "x"}).status_code == 401
    r = client.post("/api/admin/login", json={"email": "bogus@example.com", "password": "x"})
    assert r.status_code == 429 and "retry-after" in r.headers


def test_admin_dashboard_status_export_search(client, make_admin):
    headers = make_admin()
    demo = simple(n=3)
    demo["name"] = "=1+1"
    reg = post(client, demo).json()["data"]
    assert post(client, simple("Job Fair Recruiter", 4)).status_code == 201
    assert client.get("/api/admin/registrations", headers=headers, params={"q": "%"}).json()["meta"]["total"] == 0
    listing = client.get("/api/admin/registrations", headers=headers, params={"event": "Hackathon", "page_size": 1}).json()
    assert listing["meta"]["total"] == 1
    assert listing["data"][0]["name"] == "=1+1"
    stats = client.get("/api/admin/analytics", headers=headers).json()["data"]
    assert stats["total_registrations"] == 2 and stats["by_event"]["job_fair_recruiter"] == 1
    csv = client.get("/api/admin/registrations/export", headers=headers)
    assert csv.status_code == 200 and "'=1+1" in csv.text
    url = "/api/admin/registrations/" + reg["code"]
    assert client.patch(url, headers=headers, json={"status": "Rejected", "note": "Rejected by staff"}).status_code == 200
    assert client.patch(url, headers=headers, json={"status": "Approved"}).status_code == 409
    assert post(client, demo).status_code == 201
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(AuditLog)) == 2
        assert db.scalar(select(func.count()).select_from(StatusHistory)) == 4


def test_cors_body_and_health(client):
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").status_code == 200
    assert len(client.get("/api/events").json()["data"]) == 4
    r = client.options("/api/registrations/simple", headers={"Origin": "http://localhost:5173",
                       "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "idempotency-key"})
    assert r.status_code == 200 and r.headers["access-control-allow-origin"] == "http://localhost:5173"
    denied = client.options("/api/registrations/simple", headers={"Origin": "https://evil.example",
                             "Access-Control-Request-Method": "POST"})
    assert denied.status_code == 400
    r = client.post("/api/registrations/simple", content=b"x" * 70000, headers={"Content-Type": "application/json"})
    assert r.status_code == 413


def test_mocked_ses_worker(client):
    assert post(client, simple()).status_code == 201
    class FakeSES:
        def send_email(self, **kwargs):
            assert kwargs["Destination"]["ToAddresses"] == ["user1@example.com"]
            assert kwargs["FromEmailAddress"] == "events@example.com"
            assert "not approval" in kwargs["Content"]["Simple"]["Body"]["Text"]["Data"]
    assert send_once(FakeSES())
    assert not send_once(FakeSES())
    with SessionLocal() as db:
        assert db.scalar(select(EmailJob.state)) == "sent"


def test_failed_ses_does_not_lose_registration(client):
    assert post(client, simple()).status_code == 201
    class FailedSES:
        def send_email(self, **kwargs):
            raise RuntimeError("Mocked failure")
    assert send_once(FailedSES())
    with SessionLocal() as db:
        job = db.scalar(select(EmailJob))
        assert job.state == "pending" and job.attempts == 1
        assert db.scalar(select(func.count()).select_from(Registration)) == 1
