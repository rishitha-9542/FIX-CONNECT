"""Add settlement dispute tickets, evidence, ledger adjustment & audit log tables

Revision ID: 20261207_58
Revises: 20261207_57
Create Date: 2026-12-07 16:12:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_58"
down_revision = "20261207_57"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "sdp_dispute_tickets"):
        op.create_table(
            "sdp_dispute_tickets",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("ticket_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("booking_id", sa.Integer(), nullable=False, index=True),
            sa.Column("dispute_category", sa.String(length=32), nullable=False, index=True),
            sa.Column("claimed_amount_inr", sa.Float(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sdp_evidence_items"):
        op.create_table(
            "sdp_evidence_items",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("evidence_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("sdp_dispute_tickets.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("evidence_type", sa.String(length=32), nullable=False),
            sa.Column("notes", sa.String(length=240), nullable=False),
            sa.Column("submitted_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sdp_ledger_adjustments"):
        op.create_table(
            "sdp_ledger_adjustments",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("adj_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("sdp_dispute_tickets.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("direction", sa.String(length=24), nullable=False),
            sa.Column("amount_inr", sa.Float(), nullable=False),
            sa.Column("approved_by_admin_id", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sdp_payout_holds_log"):
        op.create_table(
            "sdp_payout_holds_log",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("audit_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("sdp_dispute_tickets.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("actor_role", sa.String(length=24), nullable=False),
            sa.Column("decision_note", sa.String(length=200), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "sdp_payout_holds_log",
        "sdp_ledger_adjustments",
        "sdp_evidence_items",
        "sdp_dispute_tickets",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
