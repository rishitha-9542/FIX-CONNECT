"""Add persistent dispute arbitration and 30-day warranty claim tables

Revision ID: 20261203_01
Revises:
Create Date: 2026-12-03 19:25:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261203_01"
down_revision = None
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "disputes"):
        op.create_table(
            "disputes",
            sa.Column("id", sa.String(length=32), primary_key=True),
            sa.Column("booking_id", sa.String(length=20), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=True, index=True),
            sa.Column("dispute_type", sa.String(length=50), nullable=False),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("claimed_amount", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("severity", sa.String(length=20), nullable=False),
            sa.Column("status", sa.String(length=30), nullable=False, index=True),
            sa.Column("sla_deadline", sa.String(length=64), nullable=False),
            sa.Column("settlement_decision", sa.String(length=64), nullable=True),
            sa.Column("refund_to_customer", sa.Numeric(precision=10, scale=2), nullable=True),
            sa.Column("technician_penalty_deduction", sa.Integer(), nullable=True),
            sa.Column("arbitration_notes", sa.Text(), nullable=True),
            sa.Column("resolved_by_admin_id", sa.Integer(), nullable=True),
            sa.Column("resolved_at", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dispute_evidence"):
        op.create_table(
            "dispute_evidence",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "dispute_id",
                sa.String(length=32),
                sa.ForeignKey("disputes.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("evidence_code", sa.String(length=20), nullable=False),
            sa.Column("uploader_role", sa.String(length=20), nullable=False),
            sa.Column("uploader_id", sa.Integer(), nullable=False),
            sa.Column("evidence_type", sa.String(length=30), nullable=False),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("uri", sa.String(length=512), nullable=False),
            sa.Column("notes", sa.Text(), nullable=False),
            sa.Column("uploaded_at", sa.String(length=64), nullable=False),
        )

    if not _table_exists(bind, "dispute_messages"):
        op.create_table(
            "dispute_messages",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "dispute_id",
                sa.String(length=32),
                sa.ForeignKey("disputes.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("message_code", sa.String(length=20), nullable=False),
            sa.Column("sender_role", sa.String(length=20), nullable=False),
            sa.Column("sender_id", sa.Integer(), nullable=False),
            sa.Column("sender_name", sa.String(length=150), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("created_at", sa.String(length=64), nullable=False),
        )

    if not _table_exists(bind, "warranty_claims"):
        op.create_table(
            "warranty_claims",
            sa.Column("id", sa.String(length=32), primary_key=True),
            sa.Column("original_booking_id", sa.String(length=20), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("symptom", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("claim_date", sa.String(length=64), nullable=False),
            sa.Column("days_since_repair", sa.Integer(), nullable=False),
            sa.Column("is_covered", sa.Boolean(), nullable=False),
            sa.Column("status", sa.String(length=30), nullable=False, index=True),
            sa.Column("revisit_booking_id", sa.String(length=32), nullable=True),
            sa.Column("inspection_fee_charged", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("labor_fee_charged", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for table in ("warranty_claims", "dispute_messages", "dispute_evidence", "disputes"):
        if _table_exists(bind, table):
            op.drop_table(table)
