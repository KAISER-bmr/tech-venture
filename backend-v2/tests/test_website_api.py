"""Contract tests for the actual React registration pages."""
import json
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.config import settings
from app.db import SessionLocal
from app.models import Person, Registration, Resume
from app.resumes import MAX_RESUME_BYTES

# A harmless signature/trailer fixture; this is not a malware scan or PDF parser test.
PDF = b"%PDF-1.4\n% fictional local test fixture\n%%EOF\n"


def participant(n=1, organization=True):
    return {"full_name": f"Website Test {n}", "email": f"web{n}@example.com",
            "phone": f"987321{n:04d}", "organization_type": "College" if organization else None,
            "organization_name": "PCU" if organization else None}


def post(client, path, data, key=None):
    return client.post("/api/v2/registrations/" + path, json=data,
                       headers={"Idempotency-Key": key or uuid4().hex})


def job(client, data, file=None, key=None):
    fields = {"payload": (None, json.dumps(data))}
    if file is not None:
        fields["resume"] = file
    return client.post("/api/v2/registrations/job-fair", files=fields,
                       headers={"Idempotency-Key": key or uuid4().hex})


@pytest.mark.parametrize("size", [1, 2, 3, 4, 5])
def test_hackathon_team_limits(client, size):
    data = {"team_name": "Actual Frontend Team", "leader": participant(),
            "members": [participant(i) for i in range(2, size + 1)], "consent": True}
    result = post(client, "hackathon", data)
    assert result.status_code == (201 if 2 <= size <= 4 else 422), result.text
    if 2 <= size <= 4:
        with SessionLocal() as db:
            people = list(db.scalars(select(Person)))
            assert len(people) == size
            assert all(p.organization_type == "College" and p.organization == "PCU" for p in people)


@pytest.mark.parametrize("mode,size,expected", [
    ("individual", 1, 201), ("individual", 2, 422), ("team", 1, 422),
    ("team", 2, 201), ("team", 4, 201), ("team", 5, 422),
])
def test_startup_team_limits(client, mode, size, expected):
    payload = {"mode": mode, "team_name": "Startup Team" if mode == "team" else None,
               "participant": participant(), "members": [participant(i) for i in range(2, size + 1)],
               "startup_name": None, "startup_description": "Optional idea details", "consent": True}
    response = post(client, "startup", payload)
    assert response.status_code == expected, response.text


def test_website_duplicate_and_consent(client):
    data = {"team_name": "Team", "leader": participant(), "members": [participant(2)], "consent": True}
    key = uuid4().hex
    first = post(client, "hackathon", data, key)
    assert first.status_code == 201, first.text
    assert first.json() == post(client, "hackathon", data, key).json()
    assert post(client, "hackathon", data).status_code == 409
    assert post(client, "hackathon", {**data, "leader": participant(3), "members": [participant(4)], "consent": False}).status_code == 422
    assert post(client, "hackathon", {**data, "leader": participant(3, False), "members": [participant(4)]}).status_code == 422
    assert post(client, "hackathon", {**data, "leader": participant(3), "members": [participant(3)]}).status_code == 422


def test_job_fair_without_resume(client, make_admin):
    data = {"participant": participant(1, False), "consent": True}
    response = job(client, data)
    assert response.status_code == 201, response.text
    receipt = response.json()["data"]
    assert not receipt["resume_received"]
    headers = make_admin()
    detail = client.get("/api/admin/registrations/" + receipt["code"], headers=headers).json()["data"]
    assert detail["resume"] is None and detail["members"][0]["organization"] is None


def test_job_fair_private_resume_and_retry(client, tmp_path, monkeypatch, make_admin):
    monkeypatch.setattr(settings, "resume_backend", "local")
    monkeypatch.setattr(settings, "resume_local_dir", str(tmp_path))
    data = {"participant": participant(), "consent": True}
    file = ("resume.pdf", PDF, "application/pdf")
    key = uuid4().hex
    response = job(client, data, file, key)
    assert response.status_code == 201, response.text
    receipt = response.json()["data"]
    assert receipt["resume_received"]
    assert job(client, data, file, key).json() == response.json()
    assert job(client, data, ("new.pdf", PDF, "application/pdf"), key).status_code == 422
    assert job(client, data, file).status_code == 409
    with SessionLocal() as db:
        doc = db.scalar(select(Resume))
        assert doc.scan_status == "pending"
        assert (tmp_path / doc.storage_key).read_bytes() == PDF
        assert db.scalar(select(func.count()).select_from(Resume)) == 1
    headers = make_admin()
    details = client.get("/api/admin/registrations/" + receipt["code"], headers=headers).json()["data"]
    assert details["resume"] == {"filename": "resume.pdf", "size_bytes": len(PDF), "scan_status": "pending"}
    assert "storage_key" not in details["resume"]
    assert client.get("/api/admin/registrations/" + receipt["code"]).status_code == 401


@pytest.mark.parametrize("attachment", [
    ("notpdf.exe", PDF, "application/pdf"),
    ("fake.pdf", b"this is not a PDF", "application/pdf"),
    ("fake.pdf", b"%PDF-1.4\nno end", "application/pdf"),
    ("resume.pdf", PDF, "text/plain"),
])
def test_invalid_pdf_rejected(client, monkeypatch, tmp_path, attachment):
    monkeypatch.setattr(settings, "resume_backend", "local")
    monkeypatch.setattr(settings, "resume_local_dir", str(tmp_path))
    response = job(client, {"participant": participant(), "consent": True}, attachment)
    assert response.status_code == 422, response.text
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Registration)) == 0
    assert not list(tmp_path.glob("**/*.pdf"))


def test_oversize_resume_rejected(client, monkeypatch):
    monkeypatch.setattr(settings, "resume_backend", "local")
    big = b"%PDF-" + b"0" * MAX_RESUME_BYTES + b"%%EOF"
    response = job(client, {"participant": participant(), "consent": True},
                   ("big.pdf", big, "application/pdf"))
    assert response.status_code == 413, response.text


def test_upload_failure_rolls_back_registration(client, monkeypatch):
    monkeypatch.setattr(settings, "resume_backend", "s3")
    monkeypatch.setattr(settings, "resume_s3_bucket", "test-private-bucket")
    def failing_client(*args, **kwargs):
        raise RuntimeError("mock AWS failure")
    monkeypatch.setattr("app.resumes.boto3.client", failing_client)
    response = job(client, {"participant": participant(), "consent": True},
                   ("resume.pdf", PDF, "application/pdf"))
    assert response.status_code == 503
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Registration)) == 0
        assert db.scalar(select(func.count()).select_from(Resume)) == 0


def test_mocked_s3_quarantine_upload(client, monkeypatch):
    monkeypatch.setattr(settings, "resume_backend", "s3")
    monkeypatch.setattr(settings, "resume_s3_bucket", "test-private-bucket")
    calls = []
    class FakeS3:
        def put_object(self, **kwargs):
            calls.append(kwargs)
    monkeypatch.setattr("app.resumes.boto3.client", lambda *a, **k: FakeS3())
    data = {"participant": participant(), "consent": True}
    key = uuid4().hex
    file = ("resume.pdf", PDF, "application/pdf")
    assert job(client, data, file, key).status_code == 201
    assert job(client, data, file, key).status_code == 201
    assert len(calls) == 1
    assert calls[0]["Bucket"] == "test-private-bucket"
    assert calls[0]["Key"].startswith("quarantine/resumes/")
    assert calls[0]["ServerSideEncryption"] == "AES256"
    assert calls[0]["Body"] == PDF
    assert "ACL" not in calls[0]


def test_team_analytics_excludes_individual_startup(client, make_admin):
    solo = {
        "mode": "individual",
        "participant": participant(1),
        "members": [],
        "consent": True,
    }

    team = {
        "mode": "team",
        "team_name": "Example Startup Team",
        "participant": participant(2),
        "members": [participant(3)],
        "consent": True,
    }

    assert post(client, "startup", solo).status_code == 201
    assert post(client, "startup", team).status_code == 201

    headers = make_admin()
    response = client.get(
        "/api/admin/dashboard-stats",
        headers=headers,
    )

    assert response.status_code == 200

    stats = response.json()["data"]

    assert stats["total_registrations"] == 2
    assert stats["total_teams"] == 1
    assert stats["team_participants"] == 2