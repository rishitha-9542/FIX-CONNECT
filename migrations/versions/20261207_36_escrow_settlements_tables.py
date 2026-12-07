"""Add multi-party split payout instructions, settlement batches, holdback reserves & retry queue tables

Revision ID: 20261207_36
Revises: 20261207_35
Create Date: 2026-12-07 14:38:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_36"
down_revision = "20261207_35"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "es_settlement_batches"):
        op.create_table(
            "es_settlement_batches",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("batch_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("settlement_cycle", sa.String(length=16), nullable=False),
            sa.Column("instruction_count", sa.Integer(), nullable=False),
            sa.Column("total_gross_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("total_technician_payout_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("total_platform_fee_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("utr_digest", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_by_user_id", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "es_split_instructions"):
        op.create_table(
            "es_split_instructions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("instruction_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.String(length=32), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("gross_collected_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("platform_commission_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("gst_bucket_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("parts_supplier_split_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("tds_withheld_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("holdback_reserve_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("technician_net_payout_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("settlement_batch_id", sa.Integer(), sa.ForeignKey("es_settlement_batches.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "es_holdback_reserves"):
        op.create_table(
            "es_holdback_reserves",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("reserve_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("instruction_id", sa.Integer(), sa.ForeignKey("es_split_instructions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("reserved_amount_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("release_eligible_date", sa.String(length=10), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("release_note", sa.String(length=255), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "es_payout_retries"):
        op.create_table(
            "es_payout_retries",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("retry_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("instruction_id", sa.Integer(), sa.ForeignKey("es_split_instructions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("failure_reason", sa.String(length=200), nullable=False),
            sa.Column("attempt_count", sa.Integer(), nullable=False),
            sa.Column("max_attempts", sa.Integer(), nullable=False),
            sa.Column("next_retry_at", sa.String(length=32), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in ("es_payout_retries", "es_holdback_reserves", "es_split_instructions", "es_settlement_batches"):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
