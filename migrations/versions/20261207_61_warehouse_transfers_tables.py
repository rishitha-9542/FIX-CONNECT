"""Add inter-hub warehouse stock balances, transfer orders, gatepasses & audits

Revision ID: 20261207_61
Revises: 20261207_60
Create Date: 2026-12-07 17:22:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_61"
down_revision = "20261207_60"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "wht_hub_inventories"):
        op.create_table(
            "wht_hub_inventories",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("hub_code", sa.String(length=24), nullable=False, index=True),
            sa.Column("sku_code", sa.String(length=40), nullable=False, index=True),
            sa.Column("qty_on_hand", sa.Integer(), nullable=False),
            sa.Column("reorder_floor", sa.Integer(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "wht_transfer_orders"):
        op.create_table(
            "wht_transfer_orders",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("transfer_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("source_hub_code", sa.String(length=24), nullable=False, index=True),
            sa.Column("dest_hub_code", sa.String(length=24), nullable=False, index=True),
            sa.Column("sku_code", sa.String(length=40), nullable=False, index=True),
            sa.Column("qty_requested", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "wht_gatepass_manifests"):
        op.create_table(
            "wht_gatepass_manifests",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("gatepass_no", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("transfer_id", sa.Integer(), sa.ForeignKey("wht_transfer_orders.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("courier_partner", sa.String(length=64), nullable=False),
            sa.Column("vehicle_no", sa.String(length=24), nullable=False),
            sa.Column("dispatched_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "wht_receiving_audits"):
        op.create_table(
            "wht_receiving_audits",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("audit_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("transfer_id", sa.Integer(), sa.ForeignKey("wht_transfer_orders.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("qty_dispatched", sa.Integer(), nullable=False),
            sa.Column("qty_received", sa.Integer(), nullable=False),
            sa.Column("variance_qty", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "wht_receiving_audits",
        "wht_gatepass_manifests",
        "wht_transfer_orders",
        "wht_hub_inventories",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
