"""Add vendor portal catalog, reservations, substitution rules & 3-way match tables

Revision ID: 20261207_40
Revises: 20261207_39
Create Date: 2026-12-07 14:49:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_40"
down_revision = "20261207_39"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "vps_vendor_catalog_items"):
        op.create_table(
            "vps_vendor_catalog_items",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("sku_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("vendor_name", sa.String(length=100), nullable=False, index=True),
            sa.Column("part_name", sa.String(length=120), nullable=False),
            sa.Column("device_category", sa.String(length=48), nullable=False, index=True),
            sa.Column("unit_cost_inr", sa.Float(), nullable=False),
            sa.Column("available_qty", sa.Integer(), nullable=False),
            sa.Column("lead_time_days", sa.Integer(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "vps_stock_reservations"):
        op.create_table(
            "vps_stock_reservations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("reservation_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.Integer(), nullable=False, index=True),
            sa.Column("catalog_item_id", sa.Integer(), sa.ForeignKey("vps_vendor_catalog_items.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("qty_reserved", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "vps_substitution_rules"):
        op.create_table(
            "vps_substitution_rules",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rule_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("primary_sku", sa.String(length=40), nullable=False, index=True),
            sa.Column("alternate_sku", sa.String(length=40), nullable=False),
            sa.Column("price_delta_limit_pct", sa.Float(), nullable=False),
            sa.Column("auto_approve", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "vps_three_way_matches"):
        op.create_table(
            "vps_three_way_matches",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("match_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("po_number", sa.String(length=40), nullable=False, index=True),
            sa.Column("po_amount_inr", sa.Float(), nullable=False),
            sa.Column("grn_amount_inr", sa.Float(), nullable=False),
            sa.Column("invoice_amount_inr", sa.Float(), nullable=False),
            sa.Column("variance_inr", sa.Float(), nullable=False),
            sa.Column("match_status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "vps_three_way_matches",
        "vps_substitution_rules",
        "vps_stock_reservations",
        "vps_vendor_catalog_items",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
