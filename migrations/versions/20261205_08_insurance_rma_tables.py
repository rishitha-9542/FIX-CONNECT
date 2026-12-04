"""Add insurance protection policies, claims, OEM RMA orders, and vendor credit note tables

Revision ID: 20261205_08
Revises: 20261205_07
Create Date: 2026-12-04 14:42:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_08"
down_revision = "20261205_07"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "insurance_protection_policies"):
        op.create_table(
            "insurance_protection_policies",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("policy_number", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("appliance_id", sa.Integer(), nullable=True, index=True),
            sa.Column("appliance_category", sa.String(length=30), nullable=False, index=True),
            sa.Column("brand_name", sa.String(length=80), nullable=False),
            sa.Column("model_number", sa.String(length=80), nullable=False),
            sa.Column("serial_number", sa.String(length=80), nullable=False, index=True),
            sa.Column("invoice_value", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("purchase_date", sa.Date(), nullable=False),
            sa.Column("coverage_tier", sa.String(length=30), nullable=False, index=True),
            sa.Column("annual_premium", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("coverage_limit", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("utilized_coverage", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("deductible_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("waiting_period_days", sa.Integer(), nullable=False),
            sa.Column("start_date", sa.Date(), nullable=False),
            sa.Column("end_date", sa.Date(), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("underwritten_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "insurance_claims"):
        op.create_table(
            "insurance_claims",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("claim_number", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "policy_id",
                sa.Integer(),
                sa.ForeignKey("insurance_protection_policies.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("booking_id", sa.String(length=40), nullable=True, index=True),
            sa.Column("claim_type", sa.String(length=30), nullable=False),
            sa.Column("incident_date", sa.Date(), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("claimed_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("depreciation_deducted", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("deductible_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("approved_payout", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("fraud_risk_score", sa.Float(), nullable=False),
            sa.Column("adjudicator_notes", sa.Text(), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("adjudicated_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("adjudicated_at", sa.DateTime(), nullable=True),
            sa.Column("settled_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "oem_rma_orders"):
        op.create_table(
            "oem_rma_orders",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rma_number", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("oem_vendor_name", sa.String(length=100), nullable=False, index=True),
            sa.Column("oem_ticket_ref", sa.String(length=64), nullable=True),
            sa.Column("booking_id", sa.String(length=40), nullable=True, index=True),
            sa.Column("spare_part_sku", sa.String(length=60), nullable=False, index=True),
            sa.Column("part_description", sa.String(length=180), nullable=False),
            sa.Column("serial_or_batch_code", sa.String(length=80), nullable=False),
            sa.Column("fault_code", sa.String(length=30), nullable=False),
            sa.Column("quantity", sa.Integer(), nullable=False),
            sa.Column("unit_cost", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("claim_value", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("courier_awb", sa.String(length=64), nullable=True),
            sa.Column("return_status", sa.String(length=24), nullable=False, index=True),
            sa.Column("initiated_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("dispatched_at", sa.DateTime(), nullable=True),
            sa.Column("oem_resolved_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "oem_rma_credit_notes"):
        op.create_table(
            "oem_rma_credit_notes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("credit_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "rma_order_id",
                sa.Integer(),
                sa.ForeignKey("oem_rma_orders.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("oem_vendor_name", sa.String(length=100), nullable=False, index=True),
            sa.Column("credit_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("settlement_mode", sa.String(length=32), nullable=False),
            sa.Column("approved_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("credited_at", sa.DateTime(), nullable=False),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "oem_rma_credit_notes",
        "oem_rma_orders",
        "insurance_claims",
        "insurance_protection_policies",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
