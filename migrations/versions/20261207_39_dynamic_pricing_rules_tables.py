"""Add dynamic pricing rules, rebate vouchers, quote simulations & surge override tables

Revision ID: 20261207_39
Revises: 20261207_38
Create Date: 2026-12-07 14:46:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_39"
down_revision = "20261207_38"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "dpr_pricing_rules"):
        op.create_table(
            "dpr_pricing_rules",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rule_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("zone_code", sa.String(length=32), nullable=False, index=True),
            sa.Column("device_category", sa.String(length=48), nullable=False, index=True),
            sa.Column("season_tag", sa.String(length=24), nullable=False),
            sa.Column("time_band", sa.String(length=24), nullable=False),
            sa.Column("multiplier", sa.Float(), nullable=False),
            sa.Column("flat_rebate_inr", sa.Float(), nullable=False),
            sa.Column("max_inspection_fee_inr", sa.Float(), nullable=False),
            sa.Column("priority_order", sa.Integer(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dpr_rebate_vouchers"):
        op.create_table(
            "dpr_rebate_vouchers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("voucher_code", sa.String(length=32), nullable=False, unique=True, index=True),
            sa.Column("beneficiary_segment", sa.String(length=32), nullable=False, index=True),
            sa.Column("discount_pct", sa.Float(), nullable=False),
            sa.Column("max_discount_inr", sa.Float(), nullable=False),
            sa.Column("min_labor_inr", sa.Float(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dpr_quote_simulations"):
        op.create_table(
            "dpr_quote_simulations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("quote_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("zone_code", sa.String(length=32), nullable=False, index=True),
            sa.Column("device_category", sa.String(length=48), nullable=False),
            sa.Column("base_labor_inr", sa.Float(), nullable=False),
            sa.Column("booking_fee_inr", sa.Float(), nullable=False),
            sa.Column("inspection_fee_inr", sa.Float(), nullable=False),
            sa.Column("applied_multiplier", sa.Float(), nullable=False),
            sa.Column("rebate_inr", sa.Float(), nullable=False),
            sa.Column("final_estimate_inr", sa.Float(), nullable=False),
            sa.Column("rule_id", sa.Integer(), sa.ForeignKey("dpr_pricing_rules.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dpr_surge_overrides"):
        op.create_table(
            "dpr_surge_overrides",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("override_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("zone_code", sa.String(length=32), nullable=False, index=True),
            sa.Column("capped_multiplier", sa.Float(), nullable=False),
            sa.Column("reason", sa.String(length=200), nullable=False),
            sa.Column("approved_by_admin_id", sa.Integer(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "dpr_surge_overrides",
        "dpr_quote_simulations",
        "dpr_rebate_vouchers",
        "dpr_pricing_rules",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
