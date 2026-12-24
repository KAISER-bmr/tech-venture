from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from .models import IdCounter

def next_public_id(db: Session, prefix: str, year: int) -> str:
    """Atomic. The row stays locked until commit, so call this late. A rollback reuses the number."""
    stmt = insert(IdCounter).values(prefix=prefix, year=year, value=1).on_conflict_do_update(
        index_elements=["prefix", "year"], set_={"value": IdCounter.value + 1}
    ).returning(IdCounter.value)
    return f"TV-{prefix}-{year}-{db.execute(stmt).scalar_one():05d}"
