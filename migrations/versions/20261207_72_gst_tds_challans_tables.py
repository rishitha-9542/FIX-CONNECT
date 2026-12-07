"""Add GST and TDS challans tables

Revision ID: 20261207_72
Revises: 20261207_71
Create Date: 2026-12-07 18:34:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20261207_72"
down_revision = "20261207_71"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "gtc_challan_batches"):
        op.create_table(
            "gtc_challan_batches",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("batch_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("fiscal_period", sa.String(length=16), nullable=False, index=True),
            sa.Column("section_code", sa.String(length=16), nullable=False),
            sa.Column("total_deducted_inr", sa.Float(), nullable=False),
            sa.Column("bsr_code", sa.String(length=16), nullable=True),
            sa.Column("challan_cin", sa.String(length=32), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "gtc_tech_allocations"):
        op.create_table(
            "gtc_tech_allocations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("alloc_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("batch_id", sa.Integer(), sa.ForeignKey("gtc_challan_batches.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("gross_payout_inr", sa.Float(), nullable=False),
            sa.Column("tds_rate_pct", sa.Float(), nullable=False),
            sa.Column("tds_amount_inr", sa.Float(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "gtc_form16a_certs"):
        op.create_table(
            "gtc_form16a_certs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("cert_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("batch_id", sa.Integer(), sa.ForeignKey("gtc_challan_batches.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("quarter_label", sa.String(length=16), nullable=False),
            sa.Column("is_downloadable", sa.Boolean(), nullable=False),
            sa.Column("issued_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "gtc_gst_reconcile_logs"):
        op.create_table(
            "gtc_gst_reconcile_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("log_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("batch_id", sa.Integer(), sa.ForeignKey("gtc_challan_batches.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("gstin", sa.String(length=20), nullable=False),
            sa.Column("itc_claimed_inr", sa.Float(), nullable=False),
            sa.Column("matched", sa.Boolean(), nullable=False),
            sa.Column("recorded_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "gtc_gst_reconcile_logs",
        "gtc_form16a_certs",
        "gtc_tech_allocations",
        "gtc_challan_batches",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
