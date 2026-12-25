"""SQLAlchemy session lifecycle; PostgreSQL is the production database."""
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings

kwargs = {"pool_pre_ping": True}
if settings.database_url.startswith("sqlite"):
    kwargs["connect_args"] = {"check_same_thread": False}
    if ":memory:" in settings.database_url:
        kwargs["poolclass"] = StaticPool
else:
    kwargs.update(pool_size=settings.db_pool_size,
                  max_overflow=settings.db_max_overflow, pool_timeout=5,
                  connect_args={"connect_timeout": 5,
                                "options": "-c statement_timeout=10000"})

engine = create_engine(settings.database_url, **kwargs)

if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def sqlite_constraints(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db():
    with SessionLocal() as db:
        yield db
