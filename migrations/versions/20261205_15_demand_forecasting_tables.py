"""Add demand forecasting profiles, forecast runs, and replenishment proposal tables

Revision ID: 20261205_15
Revises: 20261205_14
Create Date: 2026-12-04 16:17:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_15"
down_revision = "20261205_14"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "fc_spare_demand_profiles"):
        op.create_table(
            "fc_spare_demand_profiles",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("sku", sa.String(length=60), nullable=False, unique=True, index=True),
            sa.Column("part_name", sa.String(length=180), nullable=False),
            sa.Column("seasonal_category", sa.String(length=40), nullable=False, index=True),
            sa.Column("warehouse_code", sa.String(length=32), nullable=False, index=True),
            sa.Column("avg_daily_demand", sa.Float(), nullable=False),
            sa.Column("demand_std_dev", sa.Float(), nullable=False),
            sa.Column("lead_time_days", sa.Float(), nullable=False),
            sa.Column("lead_time_std_dev", sa.Float(), nullable=False),
            sa.Column("unit_cost", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("ordering_cost", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("holding_rate_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("annual_usage_value", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("abc_class", sa.String(length=4), nullable=False, index=True),
            sa.Column("xyz_class", sa.String(length=4), nullable=False, index=True),
            sa.Column("current_on_hand", sa.Integer(), nullable=False),
            sa.Column("safety_stock_units", sa.Integer(), nullable=False),
            sa.Column("reorder_point_units", sa.Integer(), nullable=False),
            sa.Column("eoq_units", sa.Integer(), nullable=False),
            sa.Column("active", sa.Boolean(), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "fc_demand_forecast_runs"):
        op.create_table(
            "fc_demand_forecast_runs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("run_ref", sa.String(length=48), nullable=False, index=True),
            sa.Column(
                "profile_id",
                sa.Integer(),
                sa.ForeignKey("fc_spare_demand_profiles.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("forecast_month_num", sa.Integer(), nullable=False),
            sa.Column("projected_monthly_units", sa.Integer(), nullable=False),
            sa.Column("seasonal_index", sa.Float(), nullable=False),
            sa.Column("demand_intensity", sa.String(length=32), nullable=False),
            sa.Column("recommended_stock_cover_days", sa.Float(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "fc_replenishment_proposals"):
        op.create_table(
            "fc_replenishment_proposals",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("proposal_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "profile_id",
                sa.Integer(),
                sa.ForeignKey("fc_spare_demand_profiles.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("current_stock_at_trigger", sa.Integer(), nullable=False),
            sa.Column("reorder_point", sa.Integer(), nullable=False),
            sa.Column("proposed_qty", sa.Integer(), nullable=False),
            sa.Column("estimated_order_value", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("urgency", sa.String(length=30), nullable=False, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("approved_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("reviewed_at", sa.DateTime(), nullable=True),
        )


def downgrade() -> None:
    for tbl in (
        "fc_replenishment_proposals",
        "fc_demand_forecast_runs",
        "fc_spare_demand_profiles",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
