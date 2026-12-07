"""Add city & pincode zone expansion feasibility, demand probes, budgets & go-live tables

Revision ID: 20261207_54
Revises: 20261207_53
Create Date: 2026-12-07 15:52:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_54"
down_revision = "20261207_53"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "zxp_candidate_pincodes"):
        op.create_table(
            "zxp_candidate_pincodes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("pincode", sa.String(length=10), nullable=False, unique=True, index=True),
            sa.Column("city_name", sa.String(length=64), nullable=False, index=True),
            sa.Column("tier_class", sa.String(length=16), nullable=False),
            sa.Column("waitlist_signups", sa.Integer(), nullable=False),
            sa.Column("verified_tech_supply", sa.Integer(), nullable=False),
            sa.Column("feasibility_score", sa.Float(), nullable=False),
            sa.Column("launch_stage", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "zxp_demand_probes"):
        op.create_table(
            "zxp_demand_probes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("probe_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("pincode_id", sa.Integer(), sa.ForeignKey("zxp_candidate_pincodes.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("device_category", sa.String(length=48), nullable=False),
            sa.Column("monthly_est_volume", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "zxp_launch_budgets"):
        op.create_table(
            "zxp_launch_budgets",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("budget_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("pincode_id", sa.Integer(), sa.ForeignKey("zxp_candidate_pincodes.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("marketing_budget_inr", sa.Float(), nullable=False),
            sa.Column("hub_setup_inr", sa.Float(), nullable=False),
            sa.Column("projected_payback_months", sa.Integer(), nullable=False),
            sa.Column("approved", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "zxp_readiness_gates"):
        op.create_table(
            "zxp_readiness_gates",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("gate_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("pincode_id", sa.Integer(), sa.ForeignKey("zxp_candidate_pincodes.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("min_techs_met", sa.Boolean(), nullable=False),
            sa.Column("spares_hub_linked", sa.Boolean(), nullable=False),
            sa.Column("passed", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "zxp_readiness_gates",
        "zxp_launch_budgets",
        "zxp_demand_probes",
        "zxp_candidate_pincodes",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
