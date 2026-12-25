"""Passwords, opaque revocable sessions and database-backed rate limiting."""
import hashlib
import hmac
import secrets
import time
from datetime import timedelta

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal, engine, get_db
from app.errors import APIError
from app.models import Admin, AdminSession, RateBucket, utcnow


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=3,
                            maxmem=64 * 1024 * 1024, dklen=32)
    return f"scrypt-v1${salt.hex()}${digest.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    try:
        algorithm, salt, expected = hashed.split("$")
        if algorithm != "scrypt-v1":
            return False
        computed = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt),
                                   n=2**15, r=8, p=3,
                                   maxmem=64 * 1024 * 1024, dklen=32)
        return hmac.compare_digest(computed.hex(), expected)
    except (ValueError, TypeError):
        return False


DUMMY_PASSWORD = hash_password(secrets.token_urlsafe(32))


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def receipt_token(registration_id: str) -> str:
    return hmac.new(settings.receipt_secret.encode(), ("receipt:" + registration_id).encode(),
                    hashlib.sha256).hexdigest()


def client_ip(request: Request) -> str:
    # ONLY enable when the API is reachable solely through the trusted ALB,
    # configured to append the connecting client IP to X-Forwarded-For.
    if settings.trust_alb_forwarded_for:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.rsplit(",", 1)[-1].strip()[:128]
    return request.client.host if request.client else "unknown"


def rate_limit(key: str, limit: int, seconds: int = 60):
    """One atomic counter shared by every API replica; no unbounded process map."""
    bucket = int(time.time()) // seconds
    digest = hmac.new(settings.receipt_secret.encode(), key.encode(), hashlib.sha256).hexdigest()
    insert = pg_insert if engine.dialect.name == "postgresql" else sqlite_insert
    with SessionLocal.begin() as db:
        statement = insert(RateBucket).values(
            key=digest, window=bucket, hits=1,
            expires_at=utcnow() + timedelta(seconds=seconds * 2),
        ).on_conflict_do_update(
            index_elements=["key", "window"], set_={"hits": RateBucket.hits + 1},
        ).returning(RateBucket.hits)
        hits = db.scalar(statement)
    if hits > limit:
        raise APIError(429, "rate_limited", "Too many requests. Try again shortly.",
                       headers={"Retry-After": str(seconds - int(time.time()) % seconds)})


def login(db: Session, email: str, password: str, request: Request) -> dict:
    ip = client_ip(request)
    rate_limit("login-ip:" + ip, settings.login_ip_rate_limit, 60)
    rate_limit("login-pair:" + ip + ":" + email, settings.login_pair_rate_limit, 60)
    admin = db.scalar(select(Admin).where(Admin.email == email, Admin.is_active.is_(True)))
    valid = verify_password(password, admin.password_hash if admin else DUMMY_PASSWORD)
    if not admin or not valid:
        raise APIError(401, "invalid_credentials", "Incorrect email or password.")
    token = secrets.token_urlsafe(32)
    expires = utcnow() + timedelta(hours=settings.session_hours)
    db.add(AdminSession(token_hash=token_hash(token), admin_id=admin.id, expires_at=expires))
    db.commit()
    return {"access_token": token, "token_type": "bearer",
            "expires_at": expires, "role": admin.role, "email": admin.email}


def bearer(request: Request) -> str:
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token or len(token) > 128:
        raise APIError(401, "unauthorized", "Admin sign-in required.",
                       headers={"WWW-Authenticate": "Bearer"})
    return token


def current_admin(request: Request, db: Session = Depends(get_db)) -> Admin:
    admin = db.scalar(
        select(Admin).join(AdminSession, Admin.id == AdminSession.admin_id).where(
            AdminSession.token_hash == token_hash(bearer(request)),
            AdminSession.expires_at > utcnow(), Admin.is_active.is_(True),
        )
    )
    if admin is None:
        raise APIError(401, "unauthorized", "Your session has expired or is invalid.",
                       headers={"WWW-Authenticate": "Bearer"})
    return admin


def require_roles(*roles: str):
    def check(admin: Admin = Depends(current_admin)) -> Admin:
        if admin.role not in roles:
            raise APIError(403, "forbidden", "You do not have permission for this action.")
        return admin
    return check
