"""Add spare returns RMA, hub inspections, credit memos & defective vendor claim tables

Revision ID: 20261207_48
Revises: 20261207_47
Create Date: 2026-12-07 15:22:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_48"
down_revision = "20261207_47"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "spr_return_authorizations"):
        op.create_table(
            "spr_return_authorizations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rma_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("sku_code", sa.String(length=40), nullable=False, index=True),
            sa.Column("qty_returned", sa.Integer(), nullable=False),
            sa.Column("original_unit_cost_inr", sa.Float(), nullable=False),
            sa.Column("return_reason", sa.String(length=32), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "spr_hub_inspections"):
        op.create_table(
            "spr_hub_inspections",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("inspect_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("rma_id", sa.Integer(), sa.ForeignKey("spr_return_authorizations.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("condition_grade", sa.String(length=24), nullable=False),
            sa.Column("restock_fee_pct", sa.Float(), nullable=False),
            sa.Column("inspector_id", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "spr_credit_memos"):
        op.create_table(
            "spr_credit_memos",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("memo_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("rma_id", sa.Integer(), sa.ForeignKey("spr_return_authorizations.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("gross_value_inr", sa.Float(), nullable=False),
            sa.Column("restocking_fee_inr", sa.Float(), nullable=False),
            sa.Column("net_credit_inr", sa.Float(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "spr_defective_batch_flags"):
        op.create_table(
            "spr_defective_batch_flags",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("claim_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("sku_code", sa.String(length=40), nullable=False, index=True),
            sa.Column("vendor_name", sa.String(length=100), nullable=False),
            sa.Column("qty_defective", sa.Integer(), nullable=False),
            sa.Column("claim_status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "spr_defective_batch_flags",
        "spr_credit_memos",
        "spr_hub_inspections",
        "spr_return_authorizations",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
