"""Add warehouse bin slots, goods receipt notes, dock QC inspections, and variance claims tables

Revision ID: 20261205_13
Revises: 20261205_12
Create Date: 2026-12-04 15:54:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_13"
down_revision = "20261205_12"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "wh_bin_slots"):
        op.create_table(
            "wh_bin_slots",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("bin_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("warehouse_code", sa.String(length=32), nullable=False, index=True),
            sa.Column("zone_type", sa.String(length=30), nullable=False, index=True),
            sa.Column("aisle", sa.String(length=16), nullable=False),
            sa.Column("rack_level", sa.String(length=16), nullable=False),
            sa.Column("capacity_units", sa.Integer(), nullable=False),
            sa.Column("occupied_units", sa.Integer(), nullable=False),
            sa.Column("active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "wh_goods_receipt_notes"):
        op.create_table(
            "wh_goods_receipt_notes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("grn_number", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("po_reference", sa.String(length=48), nullable=False, index=True),
            sa.Column("vendor_name", sa.String(length=120), nullable=False, index=True),
            sa.Column("invoice_number", sa.String(length=64), nullable=False),
            sa.Column("sku", sa.String(length=60), nullable=False, index=True),
            sa.Column("part_description", sa.String(length=180), nullable=False),
            sa.Column("expected_qty", sa.Integer(), nullable=False),
            sa.Column("received_qty", sa.Integer(), nullable=False),
            sa.Column("accepted_qty", sa.Integer(), nullable=False),
            sa.Column("rejected_qty", sa.Integer(), nullable=False),
            sa.Column("unit_cost", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("warehouse_code", sa.String(length=32), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("received_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("received_at", sa.DateTime(), nullable=False),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
        )

    if not _table_exists(bind, "wh_dock_qc_inspections"):
        op.create_table(
            "wh_dock_qc_inspections",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("inspection_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "grn_id",
                sa.Integer(),
                sa.ForeignKey("wh_goods_receipt_notes.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("sample_size", sa.Integer(), nullable=False),
            sa.Column("defects_found", sa.Integer(), nullable=False),
            sa.Column("aql_threshold_pct", sa.Float(), nullable=False),
            sa.Column("defect_rate_pct", sa.Float(), nullable=False),
            sa.Column("lot_verdict", sa.String(length=24), nullable=False),
            sa.Column("inspector_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("target_bin_id", sa.Integer(), sa.ForeignKey("wh_bin_slots.id", ondelete="SET NULL"), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("inspected_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "wh_receipt_variance_claims"):
        op.create_table(
            "wh_receipt_variance_claims",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("claim_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "grn_id",
                sa.Integer(),
                sa.ForeignKey("wh_goods_receipt_notes.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("variance_type", sa.String(length=30), nullable=False, index=True),
            sa.Column("discrepancy_qty", sa.Integer(), nullable=False),
            sa.Column("claim_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("raised_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("raised_at", sa.DateTime(), nullable=False),
            sa.Column("settled_at", sa.DateTime(), nullable=True),
        )


def downgrade() -> None:
    for tbl in (
        "wh_receipt_variance_claims",
        "wh_dock_qc_inspections",
        "wh_goods_receipt_notes",
        "wh_bin_slots",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
