"""Add incentive tiers, technician adjustment entries, and monthly payout slip tables

Revision ID: 20261205_17
Revises: 20261205_16
Create Date: 2026-12-04 16:26:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_17"
down_revision = "20261205_16"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "pay_incentive_tiers"):
        op.create_table(
            "pay_incentive_tiers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("tier_code", sa.String(length=32), nullable=False, unique=True, index=True),
            sa.Column("tier_name", sa.String(length=80), nullable=False),
            sa.Column("min_sla_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("min_jobs_completed", sa.Integer(), nullable=False),
            sa.Column("bonus_per_job", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("streak_multiplier_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "pay_adjustment_entries"):
        op.create_table(
            "pay_adjustment_entries",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("entry_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("pay_month", sa.String(length=7), nullable=False, index=True),
            sa.Column("entry_type", sa.String(length=30), nullable=False, index=True),
            sa.Column("amount", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("description", sa.String(length=255), nullable=False),
            sa.Column("approved_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "pay_monthly_slips"):
        op.create_table(
            "pay_monthly_slips",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("slip_number", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("pay_month", sa.String(length=7), nullable=False, index=True),
            sa.Column("completed_jobs", sa.Integer(), nullable=False),
            sa.Column("sla_compliance_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("base_payout", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("incentive_bonus_total", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("deductions_total", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("gross_payout", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("tds_194c_deducted", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("net_payable", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("tier_achieved", sa.String(length=32), nullable=False),
            sa.Column("status", sa.String(length=16), nullable=False, index=True),
            sa.Column("utr_reference", sa.String(length=64), nullable=True),
            sa.Column("generated_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("paid_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "pay_monthly_slips",
        "pay_adjustment_entries",
        "pay_incentive_tiers",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
