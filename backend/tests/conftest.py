import os
import pytest
from safety import UnsafeTestDatabase, assert_safe

_url = os.environ.get("TEST_DATABASE_URL")
if not _url:
    pytest.exit("Set TEST_DATABASE_URL to a dedicated local *_test database. These tests ERASE data.", 2)
try:
    assert_safe(_url)
except UnsafeTestDatabase as e:
    pytest.exit(f"Refusing to run: {e}", 2)
os.environ["DATABASE_URL"] = _url  # the app under test can only see the test database
os.environ.pop("DB_SECRET_ARN", None)

from sqlalchemy import text  # noqa: E402  (after the environment is locked down)
from app import ratelimit  # noqa: E402
from app.db import SessionLocal, engine  # noqa: E402

@pytest.fixture(autouse=True)
def clean():
    assert (engine.url.database or "").endswith("_test"), "refusing to truncate a non-test database"
    ratelimit._hits.clear()
    with SessionLocal.begin() as db:
        db.execute(text("truncate registrations, id_counters, admins, outbox, uploads restart identity cascade"))
        db.execute(text("update events set registration_state='open', opens_at=null, closes_at=null"))
        db.execute(text("update events set min_team_size=1, max_team_size=4 where code='startup'"))
        db.execute(text("update events set min_team_size=2, max_team_size=5 where code='hackathon'"))
