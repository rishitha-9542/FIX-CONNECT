"""Add B2B contract SLA policies, monthly scorecards, credit notes & breach tables

Revision ID: 20261207_66
Revises: 20261207_65
Create Date: 2026-12-07 17:48:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_66"
down_revision = "20261207_65"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "bcs_contract_policies"):
        op.create_table(
            "bcs_contract_policies",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("policy_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("account_name", sa.String(length=100), nullable=False),
            sa.Column("monthly_retainer_inr", sa.Float(), nullable=False),
            sa.Column("response_sla_mins", sa.Integer(), nullable=False),
            sa.Column("uptime_target_pct", sa.Float(), nullable=False),
            sa.Column("penalty_pct_per_point", sa.Float(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
        )

    if not _table_exists(bind, "bcs_monthly_scorecards"):
        op.create_table(
            "bcs_monthly_scorecards",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("scorecard_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("policy_id", sa.Integer(), sa.ForeignKey("bcs_contract_policies.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("month_tag", sa.String(length=7), nullable=False, index=True),
            sa.Column("total_tickets", sa.Integer(), nullable=False),
            sa.Column("breached_tickets", sa.Integer(), nullable=False),
            sa.Column("achieved_uptime_pct", sa.Float(), nullable=False),
            sa.Column("sla_status", sa.String(length=20), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "bcs_sla_credit_notes"):
        op.create_table(
            "bcs_sla_credit_notes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("credit_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("scorecard_id", sa.Integer(), sa.ForeignKey("bcs_monthly_scorecards.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("credit_amount_inr", sa.Float(), nullable=False),
            sa.Column("applied_to_invoice", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "bcs_breach_incidents"):
        op.create_table(
            "bcs_breach_incidents",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("incident_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("policy_id", sa.Integer(), sa.ForeignKey("bcs_contract_policies.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("booking_id", sa.Integer(), nullable=False, index=True),
            sa.Column("delay_minutes", sa.Integer(), nullable=False),
            sa.Column("root_cause", sa.String(length=160), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "bcs_breach_incidents",
        "bcs_sla_credit_notes",
        "bcs_monthly_scorecards",
        "bcs_contract_policies",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
