"""Add dispatch wave plans, route stops, emergency insertions & mileage fuel claims tables

Revision ID: 20261207_32
Revises: 20261207_31
Create Date: 2026-12-07 11:45:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_32"
down_revision = "20261207_31"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "ro_wave_plans"):
        op.create_table(
            "ro_wave_plans",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("wave_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("service_date", sa.String(length=10), nullable=False, index=True),
            sa.Column("zone_name", sa.String(length=64), nullable=False, index=True),
            sa.Column("shift_window", sa.String(length=24), nullable=False),
            sa.Column("depot_lat", sa.Float(), nullable=False),
            sa.Column("depot_lon", sa.Float(), nullable=False),
            sa.Column("total_distance_km", sa.Float(), nullable=False),
            sa.Column("estimated_drive_min", sa.Float(), nullable=False),
            sa.Column("fuel_budget_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("co2_kg_estimate", sa.Float(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_by_user_id", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "ro_route_stops"):
        op.create_table(
            "ro_route_stops",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("stop_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("wave_id", sa.Integer(), sa.ForeignKey("ro_wave_plans.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("booking_id", sa.String(length=32), nullable=False, index=True),
            sa.Column("stop_sequence", sa.Integer(), nullable=False),
            sa.Column("customer_area", sa.String(length=80), nullable=False),
            sa.Column("latitude", sa.Float(), nullable=False),
            sa.Column("longitude", sa.Float(), nullable=False),
            sa.Column("leg_distance_km", sa.Float(), nullable=False),
            sa.Column("leg_drive_min", sa.Float(), nullable=False),
            sa.Column("service_duration_min", sa.Integer(), nullable=False),
            sa.Column("planned_eta", sa.String(length=16), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "ro_emergency_insertions"):
        op.create_table(
            "ro_emergency_insertions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("insertion_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("wave_id", sa.Integer(), sa.ForeignKey("ro_wave_plans.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("booking_id", sa.String(length=32), nullable=False, index=True),
            sa.Column("recommended_technician_id", sa.Integer(), nullable=False),
            sa.Column("insert_at_sequence", sa.Integer(), nullable=False),
            sa.Column("marginal_detour_km", sa.Float(), nullable=False),
            sa.Column("marginal_delay_min", sa.Float(), nullable=False),
            sa.Column("urgency_tier", sa.String(length=20), nullable=False),
            sa.Column("decision", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "ro_mileage_claims"):
        op.create_table(
            "ro_mileage_claims",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("claim_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("wave_id", sa.Integer(), sa.ForeignKey("ro_wave_plans.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("odometer_start_km", sa.Float(), nullable=False),
            sa.Column("odometer_end_km", sa.Float(), nullable=False),
            sa.Column("claimed_distance_km", sa.Float(), nullable=False),
            sa.Column("planned_distance_km", sa.Float(), nullable=False),
            sa.Column("variance_pct", sa.Float(), nullable=False),
            sa.Column("reimbursement_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("reviewer_note", sa.String(length=255), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in ("ro_mileage_claims", "ro_emergency_insertions", "ro_route_stops", "ro_wave_plans"):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
