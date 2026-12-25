import hashlib, hmac, secrets
from datetime import datetime, timedelta, timezone
from fastapi import Depends, Request
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from .config import settings
from .db import get_db
from .errors import ApiError
from .models import Admin, AdminSession
from .ratelimit import hit

def hash_password(pw: str) -> str:
    salt = secrets.token_bytes(16)
    return f"scrypt${salt.hex()}${hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32).hex()}"

def verify_password(pw: str, stored: str) -> bool:
    try:
        _, salt, digest = stored.split("$")
        got = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1, dklen=32).hex()
    except ValueError:
        return False
    return hmac.compare_digest(got, digest)

DUMMY = hash_password("not-a-real-password")  # unknown emails cost the same time as wrong passwords
token_hash = lambda t: hashlib.sha256(t.encode()).hexdigest()

def login(db: Session, email: str, password: str, ip: str) -> tuple[str, datetime, str]:
    hit(f"login|{ip}|{email}", 5)
    a = db.scalar(select(Admin).where(Admin.email == email, Admin.is_active))
    if not (verify_password(password, a.password_hash if a else DUMMY) and a):
        raise ApiError(401, "invalid_credentials", "Incorrect email or password.")
    db.execute(delete(AdminSession).where(AdminSession.expires_at < func.now()))
    tok, exp = secrets.token_urlsafe(32), datetime.now(timezone.utc) + timedelta(hours=settings.session_hours)
    db.add(AdminSession(token_hash=token_hash(tok), admin_id=a.id, expires_at=exp)); db.commit()
    return tok, exp, a.role

def _bearer(r: Request) -> str:
    h = r.headers.get("authorization", "")
    return h[7:] if h.lower().startswith("bearer ") else ""

def get_admin(request: Request, db: Session = Depends(get_db)) -> Admin:
    tok = _bearer(request)
    a = tok and db.scalar(select(Admin).join(AdminSession, AdminSession.admin_id == Admin.id).where(
        AdminSession.token_hash == token_hash(tok), AdminSession.expires_at > func.now(), Admin.is_active))
    if not a: raise ApiError(401, "unauthorized", "Please log in.")
    return a

def require(*roles: str):
    def dep(admin: Admin = Depends(get_admin)) -> Admin:
        if admin.role not in roles: raise ApiError(403, "forbidden", "You do not have permission.")
        return admin
    return dep
