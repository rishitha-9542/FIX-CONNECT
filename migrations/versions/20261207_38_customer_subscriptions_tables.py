"""Add customer subscriptions, membership plans, benefit redemptions & dunning tables

Revision ID: 20261207_38
Revises: 20261207_37
Create Date: 2026-12-07 14:43:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_38"
down_revision = "20261207_37"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "sub_membership_plans"):
        op.create_table(
            "sub_membership_plans",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("plan_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("plan_name", sa.String(length=100), nullable=False),
            sa.Column("tier", sa.String(length=24), nullable=False, index=True),
            sa.Column("billing_cycle", sa.String(length=16), nullable=False),
            sa.Column("price_inr", sa.Float(), nullable=False),
            sa.Column("free_inspections_quota", sa.Integer(), nullable=False),
            sa.Column("annual_coverage_cap_inr", sa.Float(), nullable=False),
            sa.Column("labor_discount_pct", sa.Float(), nullable=False),
            sa.Column("priority_sla_hours", sa.Integer(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sub_customer_subscriptions"):
        op.create_table(
            "sub_customer_subscriptions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("subscription_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("plan_id", sa.Integer(), sa.ForeignKey("sub_membership_plans.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("start_date", sa.String(length=10), nullable=False),
            sa.Column("renewal_date", sa.String(length=10), nullable=False, index=True),
            sa.Column("inspections_used", sa.Integer(), nullable=False),
            sa.Column("coverage_claimed_inr", sa.Float(), nullable=False),
            sa.Column("auto_renew", sa.Boolean(), nullable=False),
            sa.Column("dunning_stage", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sub_benefit_redemptions"):
        op.create_table(
            "sub_benefit_redemptions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("redemption_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("subscription_id", sa.Integer(), sa.ForeignKey("sub_customer_subscriptions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("booking_id", sa.Integer(), nullable=False, index=True),
            sa.Column("benefit_type", sa.String(length=32), nullable=False),
            sa.Column("discount_inr", sa.Float(), nullable=False),
            sa.Column("notes", sa.String(length=240), nullable=True),
            sa.Column("redeemed_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sub_dunning_attempts"):
        op.create_table(
            "sub_dunning_attempts",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("attempt_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("subscription_id", sa.Integer(), sa.ForeignKey("sub_customer_subscriptions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("attempt_number", sa.Integer(), nullable=False),
            sa.Column("channel", sa.String(length=16), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("amount_due_inr", sa.Float(), nullable=False),
            sa.Column("grace_until", sa.String(length=10), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "sub_dunning_attempts",
        "sub_benefit_redemptions",
        "sub_customer_subscriptions",
        "sub_membership_plans",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
