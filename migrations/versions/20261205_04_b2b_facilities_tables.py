"""Add B2B enterprise accounts, facility sites, commercial assets, work orders, and consolidated invoices

Revision ID: 20261205_04
Revises: 20261205_03
Create Date: 2026-12-04 14:05:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_04"
down_revision = "20261205_03"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "b2b_accounts"):
        op.create_table(
            "b2b_accounts",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("account_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("company_name", sa.String(length=180), nullable=False),
            sa.Column("industry_sector", sa.String(length=30), nullable=False, index=True),
            sa.Column("gstin", sa.String(length=15), nullable=False),
            sa.Column("pan_number", sa.String(length=10), nullable=False),
            sa.Column("billing_email", sa.String(length=180), nullable=False),
            sa.Column("billing_address", sa.Text(), nullable=False),
            sa.Column("credit_limit", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("payment_terms_days", sa.Integer(), nullable=False),
            sa.Column("sla_tier", sa.String(length=24), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("account_manager_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "facility_sites"):
        op.create_table(
            "facility_sites",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("account_id", sa.Integer(), sa.ForeignKey("b2b_accounts.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("site_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("site_name", sa.String(length=160), nullable=False),
            sa.Column("city", sa.String(length=100), nullable=False, index=True),
            sa.Column("state_code", sa.String(length=4), nullable=False, index=True),
            sa.Column("pincode", sa.String(length=6), nullable=False, index=True),
            sa.Column("address", sa.Text(), nullable=False),
            sa.Column("contact_name", sa.String(length=120), nullable=False),
            sa.Column("contact_phone", sa.String(length=20), nullable=False),
            sa.Column("criticality_tier", sa.String(length=16), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true(), index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "facility_assets"):
        op.create_table(
            "facility_assets",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("site_id", sa.Integer(), sa.ForeignKey("facility_sites.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("asset_tag", sa.String(length=50), nullable=False, unique=True, index=True),
            sa.Column("equipment_type", sa.String(length=80), nullable=False, index=True),
            sa.Column("manufacturer", sa.String(length=100), nullable=False),
            sa.Column("model_number", sa.String(length=100), nullable=False),
            sa.Column("serial_number", sa.String(length=80), nullable=False, index=True),
            sa.Column("capacity_rating", sa.String(length=60), nullable=True),
            sa.Column("installed_on", sa.Date(), nullable=False),
            sa.Column("warranty_expires_on", sa.Date(), nullable=True),
            sa.Column("pm_interval_days", sa.Integer(), nullable=False),
            sa.Column("last_serviced_on", sa.Date(), nullable=True),
            sa.Column("health_status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "b2b_consolidated_invoices"):
        op.create_table(
            "b2b_consolidated_invoices",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("invoice_number", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("account_id", sa.Integer(), sa.ForeignKey("b2b_accounts.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("billing_period", sa.String(length=7), nullable=False, index=True),
            sa.Column("work_order_count", sa.Integer(), nullable=False),
            sa.Column("gross_subtotal", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("sla_credit_total", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("taxable_value", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("cgst_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("sgst_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("igst_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("tds_deductible_194c", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("net_payable", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("due_date", sa.Date(), nullable=False, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("paid_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "commercial_work_orders"):
        op.create_table(
            "commercial_work_orders",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("work_order_number", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("account_id", sa.Integer(), sa.ForeignKey("b2b_accounts.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("site_id", sa.Integer(), sa.ForeignKey("facility_sites.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("asset_id", sa.Integer(), sa.ForeignKey("facility_assets.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("work_type", sa.String(length=24), nullable=False, index=True),
            sa.Column("priority", sa.String(length=16), nullable=False),
            sa.Column("scope_summary", sa.Text(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("assigned_technician_id", sa.Integer(), sa.ForeignKey("technicians.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("sla_due_at", sa.DateTime(), nullable=False, index=True),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
            sa.Column("sla_breached", sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
            sa.Column("labor_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("parts_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("sla_penalty_credit", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("invoice_id", sa.Integer(), sa.ForeignKey("b2b_consolidated_invoices.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for table_name in (
        "commercial_work_orders",
        "b2b_consolidated_invoices",
        "facility_assets",
        "facility_sites",
        "b2b_accounts",
    ):
        if _table_exists(bind, table_name):
            op.drop_table(table_name)
