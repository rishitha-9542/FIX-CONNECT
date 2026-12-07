"""Add COD cash collection float limits, entries, deposit batches & shortfall tables

Revision ID: 20261207_44
Revises: 20261207_43
Create Date: 2026-12-07 15:06:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_44"
down_revision = "20261207_43"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "cod_float_limits"):
        op.create_table(
            "cod_float_limits",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, unique=True, index=True),
            sa.Column("max_cash_hold_inr", sa.Float(), nullable=False),
            sa.Column("current_cash_inr", sa.Float(), nullable=False),
            sa.Column("dispatch_blocked", sa.Boolean(), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cod_collection_entries"):
        op.create_table(
            "cod_collection_entries",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("receipt_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.Integer(), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("amount_inr", sa.Float(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("collected_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cod_deposit_batches"):
        op.create_table(
            "cod_deposit_batches",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("batch_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("expected_inr", sa.Float(), nullable=False),
            sa.Column("deposited_inr", sa.Float(), nullable=False),
            sa.Column("variance_inr", sa.Float(), nullable=False),
            sa.Column("deposit_channel", sa.String(length=24), nullable=False),
            sa.Column("verified_status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cod_shortfall_adjustments"):
        op.create_table(
            "cod_shortfall_adjustments",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("adj_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("batch_id", sa.Integer(), sa.ForeignKey("cod_deposit_batches.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("shortfall_inr", sa.Float(), nullable=False),
            sa.Column("deducted_from_payout", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "cod_shortfall_adjustments",
        "cod_deposit_batches",
        "cod_collection_entries",
        "cod_float_limits",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
