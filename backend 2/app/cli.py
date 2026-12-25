"""Create an admin:  python -m app.cli you@college.edu 'a-long-password' super_admin"""
import sys
from .auth import hash_password
from .db import SessionLocal
from .models import Admin

email, pw, role = sys.argv[1:4]
assert len(pw) >= 12 and role in ("super_admin", "organizer", "viewer"), "password >= 12 chars; role invalid"
with SessionLocal.begin() as db:
    db.add(Admin(email=email.lower(), password_hash=hash_password(pw), role=role))
print("created", email, role)
