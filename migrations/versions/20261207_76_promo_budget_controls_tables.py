"""Add promo budget controls tables

Revision ID: 20261207_76
Revises: 20261207_75
Create Date: 2026-12-07 18:58:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20261207_76"
down_revision = "20261207_75"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "pbc_campaign_caps"):
        op.create_table(
            "pbc_campaign_caps",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("campaign_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("city_code", sa.String(length=24), nullable=False, index=True),
            sa.Column("budget_limit_inr", sa.Float(), nullable=False),
            sa.Column("spent_inr", sa.Float(), nullable=False),
            sa.Column("min_roas_target", sa.Float(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "pbc_burn_ledger"):
        op.create_table(
            "pbc_burn_ledger",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("burn_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("pbc_campaign_caps.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("booking_ref", sa.String(length=48), nullable=False),
            sa.Column("discount_inr", sa.Float(), nullable=False),
            sa.Column("revenue_attributed_inr", sa.Float(), nullable=False),
            sa.Column("recorded_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "pbc_circuit_trips"):
        op.create_table(
            "pbc_circuit_trips",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("trip_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("pbc_campaign_caps.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("reason", sa.String(length=140), nullable=False),
            sa.Column("tripped_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "pbc_coupon_locks"):
        op.create_table(
            "pbc_coupon_locks",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("pbc_campaign_caps.id", ondelete="CASCADE"), nullable=False, unique=True, index=True),
            sa.Column("coupon_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("is_locked", sa.Boolean(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "pbc_coupon_locks",
        "pbc_circuit_trips",
        "pbc_burn_ledger",
        "pbc_campaign_caps",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
