"""registration state, secret lookup tokens, upload tracking"""
import sqlalchemy as sa
from alembic import op

revision, down_revision, branch_labels, depends_on = "0002", "0001", None, None

def upgrade() -> None:
    # Existing events become "draft" (closed). Open them with PATCH /api/admin/events/{code}.
    op.add_column("events", sa.Column("registration_state", sa.Text(), server_default="draft", nullable=False))
    op.create_check_constraint(op.f("ck_events_registration_state"), "events", "registration_state in ('draft','open','closed')")
    op.add_column("registrations", sa.Column("lookup_token", sa.String(32), nullable=True))
    op.execute("update registrations set lookup_token = replace(gen_random_uuid()::text, '-', '')")
    op.alter_column("registrations", "lookup_token", nullable=False)
    op.create_unique_constraint(op.f("uq_registrations_lookup_token"), "registrations", ["lookup_token"])
    op.create_table("uploads",
        sa.Column("id", sa.Integer(), nullable=False), sa.Column("s3_key", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False), sa.Column("state", sa.Text(), server_default="issued", nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_uploads")), sa.UniqueConstraint("s3_key", name=op.f("uq_uploads_s3_key")),
        sa.CheckConstraint("kind in ('resume','pitch_deck')", name=op.f("ck_uploads_kind")),
        sa.CheckConstraint("state in ('issued','attached')", name=op.f("ck_uploads_state")))

def downgrade() -> None:
    op.drop_table("uploads")
    op.drop_constraint(op.f("uq_registrations_lookup_token"), "registrations")
    op.drop_column("registrations", "lookup_token")
    op.drop_constraint(op.f("ck_events_registration_state"), "events")
    op.drop_column("events", "registration_state")
