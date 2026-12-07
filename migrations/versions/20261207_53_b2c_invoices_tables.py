"""Add B2C customer GST tax invoices, lines, credit notes & delivery log tables

Revision ID: 20261207_53
Revises: 20261207_52
Create Date: 2026-12-07 15:48:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_53"
down_revision = "20261207_52"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "inv_customer_invoices"):
        op.create_table(
            "inv_customer_invoices",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("invoice_number", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.Integer(), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("place_of_supply_state", sa.String(length=32), nullable=False),
            sa.Column("subtotal_inr", sa.Float(), nullable=False),
            sa.Column("cgst_inr", sa.Float(), nullable=False),
            sa.Column("sgst_inr", sa.Float(), nullable=False),
            sa.Column("grand_total_inr", sa.Float(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "inv_invoice_lines"):
        op.create_table(
            "inv_invoice_lines",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("invoice_id", sa.Integer(), sa.ForeignKey("inv_customer_invoices.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("line_type", sa.String(length=24), nullable=False),
            sa.Column("description", sa.String(length=140), nullable=False),
            sa.Column("hsn_sac_code", sa.String(length=16), nullable=False),
            sa.Column("qty", sa.Integer(), nullable=False),
            sa.Column("unit_price_inr", sa.Float(), nullable=False),
            sa.Column("tax_rate_pct", sa.Float(), nullable=False),
            sa.Column("line_total_inr", sa.Float(), nullable=False),
        )

    if not _table_exists(bind, "inv_credit_notes"):
        op.create_table(
            "inv_credit_notes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("credit_note_no", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("invoice_id", sa.Integer(), sa.ForeignKey("inv_customer_invoices.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("refund_amount_inr", sa.Float(), nullable=False),
            sa.Column("reason", sa.String(length=160), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "inv_dispatch_logs"):
        op.create_table(
            "inv_dispatch_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("delivery_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("invoice_id", sa.Integer(), sa.ForeignKey("inv_customer_invoices.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("channel", sa.String(length=16), nullable=False),
            sa.Column("recipient", sa.String(length=100), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False),
            sa.Column("sent_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "inv_dispatch_logs",
        "inv_credit_notes",
        "inv_invoice_lines",
        "inv_customer_invoices",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
