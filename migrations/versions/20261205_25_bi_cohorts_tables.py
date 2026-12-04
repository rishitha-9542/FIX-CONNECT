"""Add BI customer cohorts, category margin waterfalls, and technician unit economics tables

Revision ID: 20261205_25
Revises: 20261205_24
Create Date: 2026-12-04 17:51:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_25"
down_revision = "20261205_24"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "bi_customer_cohorts"):
        op.create_table(
            "bi_customer_cohorts",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("snapshot_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("cohort_month", sa.String(length=7), nullable=False, index=True),
            sa.Column("acquisition_channel", sa.String(length=30), nullable=False, index=True),
            sa.Column("initial_customers", sa.Integer(), nullable=False),
            sa.Column("month_offset", sa.Integer(), nullable=False, index=True),
            sa.Column("retained_customers", sa.Integer(), nullable=False),
            sa.Column("retention_rate_pct", sa.Float(), nullable=False),
            sa.Column("cumulative_revenue_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("acquisition_spend_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("computed_ltv_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("computed_cac_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("ltv_cac_ratio", sa.Float(), nullable=False),
            sa.Column("computed_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("cohort_month", "acquisition_channel", "month_offset", name="uq_bi_cohort_channel_offset"),
        )

    if not _table_exists(bind, "bi_margin_waterfalls"):
        op.create_table(
            "bi_margin_waterfalls",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("waterfall_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("period_month", sa.String(length=7), nullable=False, index=True),
            sa.Column("appliance_category", sa.String(length=30), nullable=False, index=True),
            sa.Column("gross_billed_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("discounts_refunds_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("net_revenue_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("parts_cogs_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("tech_payout_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("warranty_reserve_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("gateway_fees_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("contribution_margin_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("contribution_margin_pct", sa.Float(), nullable=False),
            sa.Column("recorded_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("period_month", "appliance_category", name="uq_bi_waterfall_period_category"),
        )

    if not _table_exists(bind, "bi_tech_economics"):
        op.create_table(
            "bi_tech_economics",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("econ_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("period_month", sa.String(length=7), nullable=False, index=True),
            sa.Column("jobs_completed", sa.Integer(), nullable=False),
            sa.Column("gross_revenue_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("incentive_payout_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("rework_cost_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("net_margin_per_job_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("onboarding_cac_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("payback_months", sa.Float(), nullable=False),
            sa.Column("computed_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("technician_id", "period_month", name="uq_bi_tech_econ_period"),
        )


def downgrade() -> None:
    for tbl in (
        "bi_tech_economics",
        "bi_margin_waterfalls",
        "bi_customer_cohorts",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
