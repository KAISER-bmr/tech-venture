from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .config import settings

engine = create_engine(
    settings.database_url, pool_pre_ping=True, pool_timeout=5,
    pool_size=settings.db_pool_size, max_overflow=settings.db_max_overflow,
    connect_args={"connect_timeout": 5,
                  "options": f"-c statement_timeout={settings.db_statement_timeout_ms}"})
SessionLocal = sessionmaker(engine, expire_on_commit=False)

def get_db():
    with SessionLocal() as db:
        yield db
