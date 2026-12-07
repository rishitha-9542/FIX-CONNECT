"""Add AMC renewal rules, expiration candidates, quotes & conversion tables

Revision ID: 20261207_60
Revises: 20261207_59
Create Date: 2026-12-07 17:18:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_60"
down_revision = "20261207_59"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "amc_renewal_rules"):
        op.create_table(
            "amc_renewal_rules",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rule_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("min_appliances", sa.Integer(), nullable=False),
            sa.Column("early_bird_days", sa.Integer(), nullable=False),
            sa.Column("loyalty_discount_pct", sa.Float(), nullable=False),
            sa.Column("multi_unit_bonus_pct", sa.Float(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
        )

    if not _table_exists(bind, "amc_expiration_candidates"):
        op.create_table(
            "amc_expiration_candidates",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("candidate_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("contract_ref", sa.String(length=48), nullable=False, index=True),
            sa.Column("appliance_count", sa.Integer(), nullable=False),
            sa.Column("days_to_expiry", sa.Integer(), nullable=False),
            sa.Column("base_renewal_inr", sa.Float(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "amc_renewal_quotes"):
        op.create_table(
            "amc_renewal_quotes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("quote_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("candidate_id", sa.Integer(), sa.ForeignKey("amc_expiration_candidates.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("discount_pct", sa.Float(), nullable=False),
            sa.Column("quoted_total_inr", sa.Float(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "amc_conversion_logs"):
        op.create_table(
            "amc_conversion_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("conv_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("quote_id", sa.Integer(), sa.ForeignKey("amc_renewal_quotes.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("payment_ref", sa.String(length=48), nullable=False),
            sa.Column("collected_inr", sa.Float(), nullable=False),
            sa.Column("converted_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "amc_conversion_logs",
        "amc_renewal_quotes",
        "amc_expiration_candidates",
        "amc_renewal_rules",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
