import uuid
import pytest
from fastapi.testclient import TestClient
from app.auth import hash_password
from app.db import SessionLocal
from app.main import app
from app.models import Admin, Outbox
from sqlalchemy import func, select

c = TestClient(app)
def person(i): return {"full_name": f"Member {i}", "email": f"m{i}@x.in", "phone": f"98765432{i:02d}", "year_or_status": "3rd year"}
STARTUP = dict(startup_name="S", description="d", problem="p", solution="s", industry="ai", stage="idea", is_operating=False)
HACK = dict(title="T", domain="ai", description="d", solution="s", tech_stack="python")

def team(events=("hackathon",), people=(0, 1), name="Team A"):
    b = dict(events=list(events), team_name=name, college="IIT", city="Mumbai", state="MH", consent=True,
             leader=person(people[0]), members=[person(i) for i in people[1:]])
    if "startup" in events: b["startup"] = STARTUP
    if "hackathon" in events: b["hackathon"] = HACK
    return b

def post(body, key=None, path="/api/registrations"):
    return c.post(path, json=body, headers={"Idempotency-Key": key or uuid.uuid4().hex})

def job(i=0): return dict(full_name="Jo", email=f"jo{i}@x.in", phone="9876500000", city="Pune", state="MH", college="COEP",
    graduation_year=2027, qualification="BTech", specialization="AI", employment_status="student", skills="python",
    preferred_roles="backend", linkedin_url="https://linkedin.com/in/jo", employment_type="full-time", consent=True)

def login(role):
    with SessionLocal.begin() as db: db.add(Admin(email=f"{role}@x.in", password_hash=hash_password("correct-horse-1"), role=role))
    r = c.post("/api/admin/login", json={"email": f"{role}@x.in", "password": "correct-horse-1"})
    return {"Authorization": "Bearer " + r.json()["data"]["access_token"]}

def test_team_flows():
    r = post(team(("startup",), people=(0,)))  # startup allows a 1-person team
    assert r.status_code == 201 and r.json()["data"]["registration_id"] == "TV-SH-2027-00001"
    assert post(team(("hackathon",), people=(5,))).status_code == 422  # hackathon needs 2+
    r = post(team(("startup", "hackathon"), people=(10, 11), name="Both")).json()["data"]
    assert r["events"] == ["startup", "hackathon"]
    assert c.get(f"/api/registrations/{r['status_token']}").json()["data"]["status"] == "submitted"
    assert c.get(f"/api/registrations/{r['registration_id']}").status_code == 404  # the readable ID is not a key
    assert c.get("/api/registrations/nope").status_code == 404

def test_validation():
    b = team(("startup", "hackathon")); del b["hackathon"]
    assert post(b).status_code == 422
    assert post(team(people=(1, 1))).status_code == 422  # same person twice
    assert c.post("/api/registrations", json=team()).status_code == 422  # no idempotency key
    bad = team(); bad["leader"]["email"] = "nope"; r = post(bad)
    assert r.status_code == 422 and "nope" not in r.text

def test_duplicates_across_teams():
    assert post(team(("hackathon",), (0, 1))).status_code == 201
    assert post(team(("startup",), (0,), "B")).status_code == 201  # other event: allowed
    r = post(team(("hackathon",), (1, 2), "C"))
    assert r.status_code == 409 and r.json()["error"]["code"] == "already_registered"

def test_idempotency():
    k, body = uuid.uuid4().hex, team()
    a, b = post(body, k), post(body, k)
    assert a.json() == b.json() and b.status_code == 201
    assert post(team(name="Other"), k).status_code == 422
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Outbox)) == 1

def test_job_fair():
    r = post(job(), path="/api/registrations/job-fair")
    assert r.status_code == 201 and r.json()["data"]["registration_id"] == "TV-JF-2027-00001"
    assert post(job(), path="/api/registrations/job-fair").status_code == 409
    bad = job(); bad["consent"] = False
    assert post(bad, path="/api/registrations/job-fair").status_code == 422

def test_admin_access_and_login_limit():
    assert c.get("/api/admin/registrations").status_code == 401
    assert c.get("/api/admin/analytics", headers={"Authorization": "Bearer junk"}).status_code == 401
    codes = [c.post("/api/admin/login", json={"email": "a@x.in", "password": "x"}).status_code for _ in range(6)]
    assert codes == [401] * 5 + [429]

def test_admin_dashboard():
    post(team(("startup", "hackathon"), (0, 1), "=cmd()"))
    post(job(), path="/api/registrations/job-fair")
    viewer, org = login("viewer"), login("organizer")
    L = lambda **q: c.get("/api/admin/registrations", params=q, headers=viewer).json()
    assert L()["meta"]["total"] == 2 and L(event="startup")["meta"]["total"] == 1
    assert L(q="m1@x.in")["data"][0]["is_combined"] and L(q="jo")["meta"]["total"] == 1 and L(q="%")["meta"]["total"] == 0
    rid = L(event="hackathon")["data"][0]["registration_id"]
    d = c.get(f"/api/admin/registrations/{rid}", headers=viewer).json()["data"]
    assert len(d["members"]) == 2 and d["members"][0]["is_leader"] and d["hackathon"]["title"] == "T"
    a = c.get("/api/admin/analytics", headers=viewer).json()["data"]
    assert a["total_registrations"] == 2 and a["combined_startup_and_hackathon"] == 1 and a["by_event"]["job_fair"] == 1
    assert c.get("/api/admin/registrations/export", headers=viewer).status_code == 403
    csv_text = c.get("/api/admin/registrations/export", headers=org).text
    assert csv_text.startswith("registration_id,") and "'=cmd()" in csv_text
    assert c.patch(f"/api/admin/registrations/{rid}", json={"status": "approved"}, headers=viewer).status_code == 403
    p = lambda s: c.patch(f"/api/admin/registrations/{rid}", json={"status": s}, headers=org)
    assert p("approved").status_code == 200 and p("rejected").status_code == 200
    assert p("approved").status_code == 409  # final
    assert post(team(("hackathon",), (0, 1), "Retry")).status_code == 201  # claims were released
