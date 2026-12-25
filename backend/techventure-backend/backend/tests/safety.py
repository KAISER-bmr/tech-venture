import os
from sqlalchemy.engine import make_url

class UnsafeTestDatabase(RuntimeError): ...

SAFE_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "postgres"}

def assert_safe(url: str) -> None:
    """Tests truncate tables. Refuse anything that is not clearly a throwaway local test database."""
    u = make_url(url)
    if not (u.database or "").endswith("_test"):
        raise UnsafeTestDatabase(f"database name '{u.database}' must end in _test")
    host = u.host or ""
    if "amazonaws.com" in host or (host not in SAFE_HOSTS and not os.environ.get("ALLOW_TEST_HOST")):
        raise UnsafeTestDatabase(f"host '{host}' is not a local test host")
