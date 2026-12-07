"""Add GST HSN/SAC catalog, tax invoices, GSTR-1 batches & ITC credit adjustments tables

Revision ID: 20261207_33
Revises: 20261207_32
Create Date: 2026-12-07 11:50:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_33"
down_revision = "20261207_32"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "gc_hsn_sac_catalog"):
        op.create_table(
            "gc_hsn_sac_catalog",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("code", sa.String(length=16), nullable=False, unique=True, index=True),
            sa.Column("code_type", sa.String(length=8), nullable=False),
            sa.Column("description", sa.String(length=200), nullable=False),
            sa.Column("gst_rate_pct", sa.Float(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "gc_tax_invoices"):
        op.create_table(
            "gc_tax_invoices",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("invoice_number", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.String(length=32), nullable=False, index=True),
            sa.Column("filing_period", sa.String(length=7), nullable=False, index=True),
            sa.Column("supply_category", sa.String(length=16), nullable=False),
            sa.Column("supplier_state_code", sa.String(length=2), nullable=False),
            sa.Column("recipient_state_code", sa.String(length=2), nullable=False),
            sa.Column("recipient_gstin", sa.String(length=15), nullable=True),
            sa.Column("hsn_sac_code", sa.String(length=16), nullable=False),
            sa.Column("taxable_value_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("gst_rate_pct", sa.Float(), nullable=False),
            sa.Column("cgst_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("sgst_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("igst_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("total_invoice_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("irn_hash", sa.String(length=64), nullable=False, unique=True),
            sa.Column("signed_qr_payload", sa.Text(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "gc_gstr1_batches"):
        op.create_table(
            "gc_gstr1_batches",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("batch_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("filing_period", sa.String(length=7), nullable=False, index=True),
            sa.Column("invoice_count", sa.Integer(), nullable=False),
            sa.Column("b2b_count", sa.Integer(), nullable=False),
            sa.Column("b2c_count", sa.Integer(), nullable=False),
            sa.Column("total_taxable_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("total_cgst_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("total_sgst_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("total_igst_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("return_checksum", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_by_user_id", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "gc_itc_adjustments"):
        op.create_table(
            "gc_itc_adjustments",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("adjustment_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("filing_period", sa.String(length=7), nullable=False, index=True),
            sa.Column("vendor_gstin", sa.String(length=15), nullable=False),
            sa.Column("source_po_ref", sa.String(length=48), nullable=False),
            sa.Column("eligible_itc_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("adjustment_type", sa.String(length=24), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in ("gc_itc_adjustments", "gc_gstr1_batches", "gc_tax_invoices", "gc_hsn_sac_catalog"):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
