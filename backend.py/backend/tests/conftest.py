import pytest
from sqlalchemy import text
from app import ratelimit
from app.db import SessionLocal

@pytest.fixture(autouse=True)
def clean():
    ratelimit._hits.clear()
    with SessionLocal.begin() as db:
        db.execute(text("truncate registrations, id_counters, admins, outbox restart identity cascade"))
