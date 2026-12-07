"""Add service catalog v2 packages, seasonal bundles, items & bundle orders tables

Revision ID: 20261207_59
Revises: 20261207_58
Create Date: 2026-12-07 16:17:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_59"
down_revision = "20261207_58"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "cat_service_packages"):
        op.create_table(
            "cat_service_packages",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("package_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("device_category", sa.String(length=48), nullable=False, index=True),
            sa.Column("package_name", sa.String(length=120), nullable=False),
            sa.Column("base_rate_inr", sa.Float(), nullable=False),
            sa.Column("inspection_fee_inr", sa.Float(), nullable=False),
            sa.Column("warranty_days", sa.Integer(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cat_seasonal_bundles"):
        op.create_table(
            "cat_seasonal_bundles",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("bundle_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("bundle_name", sa.String(length=120), nullable=False),
            sa.Column("season_tag", sa.String(length=24), nullable=False),
            sa.Column("discount_pct", sa.Float(), nullable=False),
            sa.Column("valid_until", sa.String(length=10), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
        )

    if not _table_exists(bind, "cat_bundle_items"):
        op.create_table(
            "cat_bundle_items",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("bundle_id", sa.Integer(), sa.ForeignKey("cat_seasonal_bundles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("package_id", sa.Integer(), sa.ForeignKey("cat_service_packages.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("qty", sa.Integer(), nullable=False),
        )

    if not _table_exists(bind, "cat_bundle_quotes"):
        op.create_table(
            "cat_bundle_quotes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("order_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("bundle_id", sa.Integer(), sa.ForeignKey("cat_seasonal_bundles.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("list_total_inr", sa.Float(), nullable=False),
            sa.Column("savings_inr", sa.Float(), nullable=False),
            sa.Column("net_payable_inr", sa.Float(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "cat_bundle_quotes",
        "cat_bundle_items",
        "cat_seasonal_bundles",
        "cat_service_packages",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
