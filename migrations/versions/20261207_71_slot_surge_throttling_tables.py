"""Add slot surge throttling tables

Revision ID: 20261207_71
Revises: 20261207_70
Create Date: 2026-12-07 18:28:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20261207_71"
down_revision = "20261207_70"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "sst_capacity_gates"):
        op.create_table(
            "sst_capacity_gates",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("gate_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("hub_code", sa.String(length=32), nullable=False, index=True),
            sa.Column("slot_window", sa.String(length=32), nullable=False),
            sa.Column("max_bookings", sa.Integer(), nullable=False),
            sa.Column("booked_count", sa.Integer(), nullable=False),
            sa.Column("throttle_mode", sa.String(length=24), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sst_overflow_queue"):
        op.create_table(
            "sst_overflow_queue",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("waitlist_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("gate_id", sa.Integer(), sa.ForeignKey("sst_capacity_gates.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("user_id", sa.Integer(), nullable=False, index=True),
            sa.Column("booking_ref", sa.String(length=48), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sst_reschedule_vouchers"):
        op.create_table(
            "sst_reschedule_vouchers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("voucher_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("waitlist_id", sa.Integer(), sa.ForeignKey("sst_overflow_queue.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("user_id", sa.Integer(), nullable=False, index=True),
            sa.Column("discount_inr", sa.Float(), nullable=False),
            sa.Column("booking_fee_inr", sa.Float(), nullable=False),
            sa.Column("redeemed", sa.Boolean(), nullable=False),
            sa.Column("issued_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sst_load_shed_events"):
        op.create_table(
            "sst_load_shed_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("event_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("gate_id", sa.Integer(), sa.ForeignKey("sst_capacity_gates.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("reason", sa.String(length=120), nullable=False),
            sa.Column("triggered_by", sa.String(length=40), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "sst_load_shed_events",
        "sst_reschedule_vouchers",
        "sst_overflow_queue",
        "sst_capacity_gates",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
