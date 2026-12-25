"""The tests never point at any existing deployment DB."""
import os
import tempfile
from pathlib import Path

import pytest

temp = tempfile.TemporaryDirectory(prefix="techventure-tests-")
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", f"sqlite:///{Path(temp.name) / 'test.db'}")
os.environ["RECEIPT_SECRET"] = "test-only-random-looking-value-never-use-in-production"
os.environ["OPEN_EVENTS"] = "hackathon,startup,job_fair,job_fair_recruiter"
os.environ["ALLOW_SIMPLE_REGISTRATIONS"] = "true"
os.environ["EMAIL_MODE"] = "ses"
os.environ["SES_SENDER_EMAIL"] = "events@example.com"
os.environ["REGISTRATION_RATE_LIMIT"] = "120"
os.environ["LOGIN_PAIR_RATE_LIMIT"] = "5"

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, func
from app.db import SessionLocal, engine
from app.main import app
from app.models import Base, Admin
from app.security import hash_password

# Refuse to erase data if a non-empty PostgreSQL database was supplied for tests.
@pytest.fixture(scope="session", autouse=True)
def schema():
    from sqlalchemy import inspect
    if inspect(engine).get_table_names():
        raise RuntimeError("Use a fresh, empty test database only.")
    command.upgrade(Config("alembic.ini"), "head")
    yield
    engine.dispose()
    temp.cleanup()


@pytest.fixture(autouse=True)
def clean_db(schema):
    with SessionLocal.begin() as db:
        for table in reversed(Base.metadata.sorted_tables):
            db.execute(delete(table))


@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


@pytest.fixture(scope="session")
def admin_password_hash():
    return hash_password("Testing-only-password-2027")


@pytest.fixture
def make_admin(client, admin_password_hash):
    def create(role="organizer"):
        email = role + "@example.com"
        with SessionLocal.begin() as db:
            db.add(Admin(email=email, password_hash=admin_password_hash, role=role))
        response = client.post("/api/admin/login", json={"email": email, "password": "Testing-only-password-2027"})
        assert response.status_code == 200, response.text
        return {"Authorization": "Bearer " + response.json()["data"]["access_token"]}
    return create
