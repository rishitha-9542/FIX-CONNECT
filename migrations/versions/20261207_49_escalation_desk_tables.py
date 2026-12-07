"""Add executive grievance tickets, goodwill credits, RCA logs & regulatory notices

Revision ID: 20261207_49
Revises: 20261207_48
Create Date: 2026-12-07 15:26:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_49"
down_revision = "20261207_48"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "esc_grievance_tickets"):
        op.create_table(
            "esc_grievance_tickets",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("ticket_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.Integer(), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("channel", sa.String(length=24), nullable=False),
            sa.Column("severity", sa.String(length=8), nullable=False, index=True),
            sa.Column("summary", sa.String(length=240), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "esc_goodwill_credits"):
        op.create_table(
            "esc_goodwill_credits",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("voucher_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("esc_grievance_tickets.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("amount_inr", sa.Float(), nullable=False),
            sa.Column("approved_by_admin_id", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "esc_root_cause_logs"):
        op.create_table(
            "esc_root_cause_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rca_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("esc_grievance_tickets.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("category", sa.String(length=32), nullable=False, index=True),
            sa.Column("corrective_action", sa.String(length=240), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "esc_regulatory_notices"):
        op.create_table(
            "esc_regulatory_notices",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("notice_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("esc_grievance_tickets.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("authority_name", sa.String(length=80), nullable=False),
            sa.Column("response_due_date", sa.String(length=10), nullable=False),
            sa.Column("responded", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "esc_regulatory_notices",
        "esc_root_cause_logs",
        "esc_goodwill_credits",
        "esc_grievance_tickets",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
