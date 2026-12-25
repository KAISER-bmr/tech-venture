"""Operator-only admin provisioning and database housekeeping."""
import argparse
from getpass import getpass

from pydantic import TypeAdapter, ValidationError, EmailStr
from sqlalchemy import delete, select

from app.db import SessionLocal
from app.models import Admin, AdminSession, RateBucket, utcnow
from app.security import hash_password


def validated_email(value: str) -> str:
    try:
        return str(TypeAdapter(EmailStr).validate_python(value.strip().lower()))
    except ValidationError:
        raise SystemExit("Enter a valid email address.")


def add_admin(email: str, role: str):
    email = validated_email(email)
    password = getpass("New password (minimum 14 characters): ")
    if len(password) < 14 or len(password) > 256:
        raise SystemExit("Password must contain 14–256 characters.")
    if getpass("Confirm password: ") != password:
        raise SystemExit("Passwords do not match.")
    with SessionLocal.begin() as db:
        if db.scalar(select(Admin.id).where(Admin.email == email)):
            raise SystemExit("Admin already exists; use a new account or reset it.")
        db.add(Admin(email=email, password_hash=hash_password(password), role=role))
    print("Admin account created.")


def reset_admin(email: str):
    email = validated_email(email)
    password = getpass("New password (minimum 14 characters): ")
    if len(password) < 14 or len(password) > 256 or getpass("Confirm password: ") != password:
        raise SystemExit("Password must contain 14–256 characters and match confirmation.")
    with SessionLocal.begin() as db:
        admin = db.scalar(select(Admin).where(Admin.email == email).with_for_update())
        if not admin:
            raise SystemExit("Admin not found.")
        admin.password_hash = hash_password(password)
        db.execute(delete(AdminSession).where(AdminSession.admin_id == admin.id))
    print("Password reset. Previous sessions revoked.")


def disable_admin(email: str):
    email = validated_email(email)
    with SessionLocal.begin() as db:
        admin = db.scalar(select(Admin).where(Admin.email == email).with_for_update())
        if not admin:
            raise SystemExit("Admin not found.")
        admin.is_active = False
        db.execute(delete(AdminSession).where(AdminSession.admin_id == admin.id))
    print("Admin disabled. Sessions revoked.")


def cleanup():
    with SessionLocal.begin() as db:
        sessions = db.execute(delete(AdminSession).where(AdminSession.expires_at <= utcnow())).rowcount
        buckets = db.execute(delete(RateBucket).where(RateBucket.expires_at <= utcnow())).rowcount
    print(f"Removed {sessions} expired sessions and {buckets} rate buckets.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create-admin")
    create.add_argument("email")
    create.add_argument("--role", choices=["super_admin", "organizer", "viewer"], default="organizer")
    for cmd in ("reset-admin", "disable-admin"):
        commands.add_parser(cmd).add_argument("email")
    commands.add_parser("cleanup")
    args = parser.parse_args()
    if args.command == "create-admin":
        add_admin(args.email, args.role)
    elif args.command == "reset-admin":
        reset_admin(args.email)
    elif args.command == "disable-admin":
        disable_admin(args.email)
    else:
        cleanup()


if __name__ == "__main__":
    main()
