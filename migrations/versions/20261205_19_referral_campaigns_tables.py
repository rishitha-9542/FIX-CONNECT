"""Add promo campaigns, coupon codes, and redemption log tables

Revision ID: 20261205_19
Revises: 20261205_18
Create Date: 2026-12-04 17:02:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_19"
down_revision = "20261205_18"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "cmp_promo_campaigns"):
        op.create_table(
            "cmp_promo_campaigns",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("campaign_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("name", sa.String(length=140), nullable=False),
            sa.Column("channel", sa.String(length=30), nullable=False, index=True),
            sa.Column("discount_type", sa.String(length=20), nullable=False),
            sa.Column("discount_value", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("max_discount_inr", sa.Numeric(precision=10, scale=2), nullable=True),
            sa.Column("min_order_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("allowed_cities_json", sa.Text(), nullable=False),
            sa.Column("allowed_categories_json", sa.Text(), nullable=False),
            sa.Column("total_budget_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("consumed_budget_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("max_global_uses", sa.Integer(), nullable=False),
            sa.Column("current_global_uses", sa.Integer(), nullable=False),
            sa.Column("max_uses_per_customer", sa.Integer(), nullable=False),
            sa.Column("valid_from", sa.DateTime(), nullable=False),
            sa.Column("valid_to", sa.DateTime(), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cmp_coupon_codes"):
        op.create_table(
            "cmp_coupon_codes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("coupon_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "campaign_id",
                sa.Integer(),
                sa.ForeignKey("cmp_promo_campaigns.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("usage_count", sa.Integer(), nullable=False),
            sa.Column("active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cmp_redemption_logs"):
        op.create_table(
            "cmp_redemption_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("redemption_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "campaign_id",
                sa.Integer(),
                sa.ForeignKey("cmp_promo_campaigns.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("coupon_code", sa.String(length=48), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("booking_id", sa.Integer(), nullable=True, index=True),
            sa.Column("city", sa.String(length=100), nullable=True, index=True),
            sa.Column("appliance_category", sa.String(length=100), nullable=True, index=True),
            sa.Column("order_amount_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("discount_applied_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("redeemed_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "cmp_redemption_logs",
        "cmp_coupon_codes",
        "cmp_promo_campaigns",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
