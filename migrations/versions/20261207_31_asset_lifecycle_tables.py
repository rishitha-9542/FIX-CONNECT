"""Add household appliance lifecycle, IoT telemetry, PM schedules & BER evaluations tables

Revision ID: 20261207_31
Revises: 20261207_30
Create Date: 2026-12-07 11:40:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_31"
down_revision = "20261207_30"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "al_appliance_assets"):
        op.create_table(
            "al_appliance_assets",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("asset_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("category", sa.String(length=64), nullable=False, index=True),
            sa.Column("brand", sa.String(length=80), nullable=False),
            sa.Column("model_number", sa.String(length=100), nullable=False),
            sa.Column("serial_number", sa.String(length=100), nullable=True),
            sa.Column("purchase_date", sa.String(length=10), nullable=False),
            sa.Column("purchase_price_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("expected_lifespan_years", sa.Integer(), nullable=False),
            sa.Column("annual_kwh_baseline", sa.Float(), nullable=False),
            sa.Column("health_score", sa.Integer(), nullable=False),
            sa.Column("cumulative_repair_spend_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "al_error_telemetry"):
        op.create_table(
            "al_error_telemetry",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("telemetry_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("asset_id", sa.Integer(), sa.ForeignKey("al_appliance_assets.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("error_code", sa.String(length=32), nullable=False, index=True),
            sa.Column("component_subsystem", sa.String(length=64), nullable=False),
            sa.Column("severity", sa.String(length=20), nullable=False, index=True),
            sa.Column("diagnostic_summary", sa.Text(), nullable=False),
            sa.Column("estimated_repair_cost_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("voltage_reading_v", sa.Float(), nullable=True),
            sa.Column("ambient_temp_c", sa.Float(), nullable=True),
            sa.Column("auto_pm_triggered", sa.Boolean(), nullable=False),
            sa.Column("acknowledged_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "al_pm_schedules"):
        op.create_table(
            "al_pm_schedules",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("schedule_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("asset_id", sa.Integer(), sa.ForeignKey("al_appliance_assets.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("task_title", sa.String(length=140), nullable=False),
            sa.Column("interval_days", sa.Integer(), nullable=False),
            sa.Column("next_due_date", sa.String(length=10), nullable=False, index=True),
            sa.Column("priority", sa.String(length=20), nullable=False, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("estimated_cost_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("completed_booking_id", sa.String(length=20), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "al_repair_evaluations"):
        op.create_table(
            "al_repair_evaluations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("evaluation_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("asset_id", sa.Integer(), sa.ForeignKey("al_appliance_assets.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("proposed_repair_cost_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("replacement_price_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("depreciated_book_value_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("annual_energy_savings_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("ber_ratio", sa.Float(), nullable=False),
            sa.Column("payback_months", sa.Float(), nullable=False),
            sa.Column("recommendation", sa.String(length=32), nullable=False, index=True),
            sa.Column("rationale", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in ("al_repair_evaluations", "al_pm_schedules", "al_error_telemetry", "al_appliance_assets"):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
