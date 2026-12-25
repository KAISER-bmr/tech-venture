"""Website organization fields and quarantined resume metadata.

Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("registration_people", sa.Column("organization_type", sa.String(20), nullable=True))
    op.create_table(
        "resumes",
        sa.Column("registration_id", sa.String(length=36), nullable=False),
        sa.Column("storage_backend", sa.String(length=12), nullable=False),
        sa.Column("storage_key", sa.String(length=160), nullable=False),
        sa.Column("original_name", sa.String(length=180), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("scan_status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("size_bytes > 0 AND size_bytes <= 5242880", name="ck_resume_size"),
        sa.CheckConstraint("storage_backend IN ('local','s3')", name="ck_resume_backend"),
        sa.CheckConstraint("scan_status IN ('pending','clean','rejected')", name="ck_resume_scan"),
        sa.ForeignKeyConstraint(["registration_id"], ["registrations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("registration_id"),
        sa.UniqueConstraint("storage_key"),
    )


def downgrade():
    op.drop_table("resumes")
    op.drop_column("registration_people", "organization_type")
