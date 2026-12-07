"""Add finance credit/debit notes, refund batches, chargebacks, and bank reconciliation tables

Revision ID: 20261205_07
Revises: 20261205_06
Create Date: 2026-12-04 14:38:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_07"
down_revision = "20261205_06"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "finance_credit_debit_notes"):
        op.create_table(
            "finance_credit_debit_notes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("note_number", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("note_type", sa.String(length=20), nullable=False, index=True),
            sa.Column("reference_invoice_number", sa.String(length=60), nullable=False, index=True),
            sa.Column("booking_id", sa.String(length=40), nullable=True, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=True, index=True),
            sa.Column("counterparty_gstin", sa.String(length=15), nullable=True),
            sa.Column("is_intrastate", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("reason_code", sa.String(length=40), nullable=False),
            sa.Column("taxable_adjustment", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("cgst_adjustment", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("sgst_adjustment", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("igst_adjustment", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("total_note_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("issued_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("issued_at", sa.DateTime(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "finance_refund_batches"):
        op.create_table(
            "finance_refund_batches",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("batch_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("payment_rail", sa.String(length=24), nullable=False),
            sa.Column("item_count", sa.Integer(), nullable=False),
            sa.Column("total_refund_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("bank_utr", sa.String(length=64), nullable=True),
            sa.Column("approved_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("disbursed_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "finance_chargebacks"):
        op.create_table(
            "finance_chargebacks",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("case_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.String(length=40), nullable=False, index=True),
            sa.Column("gateway_txn_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("gateway_name", sa.String(length=24), nullable=False),
            sa.Column("disputed_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("reason_code", sa.String(length=60), nullable=False),
            sa.Column("evidence_due_date", sa.Date(), nullable=False, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("representment_summary", sa.Text(), nullable=True),
            sa.Column("loss_writeoff_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "finance_bank_statement_matches"):
        op.create_table(
            "finance_bank_statement_matches",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("statement_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("bank_account_code", sa.String(length=40), nullable=False),
            sa.Column("txn_date", sa.Date(), nullable=False, index=True),
            sa.Column("bank_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("ledger_reference_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("ledger_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("variance_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("match_status", sa.String(length=28), nullable=False, index=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("matched_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for table_name in (
        "finance_bank_statement_matches",
        "finance_chargebacks",
        "finance_refund_batches",
        "finance_credit_debit_notes",
    ):
        if _table_exists(bind, table_name):
            op.drop_table(table_name)
