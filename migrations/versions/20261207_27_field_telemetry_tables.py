"""Add field telemetry geo-fence zones, check-in pings, ETA drift forecasts, and safety checklists

Revision ID: 20261207_27
Revises: 20261207_26
Create Date: 2026-12-07 05:15:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_27"
down_revision = "20261207_26"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "ft_geofence_zones"):
        op.create_table(
            "ft_geofence_zones",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("zone_code", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("zone_name", sa.String(length=140), nullable=False),
            sa.Column("city", sa.String(length=80), nullable=False, index=True),
            sa.Column("ward_code", sa.String(length=32), nullable=True, index=True),
            sa.Column("center_lat", sa.Float(), nullable=False),
            sa.Column("center_lon", sa.Float(), nullable=False),
            sa.Column("radius_meters", sa.Integer(), nullable=False),
            sa.Column("sla_arrival_minutes", sa.Integer(), nullable=False),
            sa.Column("default_traffic_band", sa.String(length=24), nullable=False),
            sa.Column("congestion_multiplier", sa.Float(), nullable=False),
            sa.Column("active", sa.Boolean(), nullable=False, index=True),
            sa.Column(
                "created_by_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
                index=True,
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "ft_checkin_pings"):
        op.create_table(
            "ft_checkin_pings",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("ping_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.String(length=32), nullable=False, index=True),
            sa.Column(
                "technician_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "zone_id",
                sa.Integer(),
                sa.ForeignKey("ft_geofence_zones.id", ondelete="SET NULL"),
                nullable=True,
                index=True,
            ),
            sa.Column("checkin_stage", sa.String(length=24), nullable=False, index=True),
            sa.Column("latitude", sa.Float(), nullable=False),
            sa.Column("longitude", sa.Float(), nullable=False),
            sa.Column("target_lat", sa.Float(), nullable=False),
            sa.Column("target_lon", sa.Float(), nullable=False),
            sa.Column("distance_to_target_km", sa.Float(), nullable=False),
            sa.Column("bearing_degrees", sa.Float(), nullable=False),
            sa.Column("speed_kmh", sa.Float(), nullable=False),
            sa.Column("geofence_entered", sa.Boolean(), nullable=False, index=True),
            sa.Column("distance_from_zone_center_m", sa.Float(), nullable=True),
            sa.Column("route_deviation_detected", sa.Boolean(), nullable=False, index=True),
            sa.Column("deviation_reason", sa.String(length=200), nullable=True),
            sa.Column("accuracy_meters", sa.Float(), nullable=False),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("recorded_at", sa.DateTime(), nullable=False, index=True),
        )

    if not _table_exists(bind, "ft_eta_forecasts"):
        op.create_table(
            "ft_eta_forecasts",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("forecast_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.String(length=32), nullable=False, index=True),
            sa.Column(
                "technician_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "zone_id",
                sa.Integer(),
                sa.ForeignKey("ft_geofence_zones.id", ondelete="SET NULL"),
                nullable=True,
                index=True,
            ),
            sa.Column(
                "ping_id",
                sa.Integer(),
                sa.ForeignKey("ft_checkin_pings.id", ondelete="SET NULL"),
                nullable=True,
                index=True,
            ),
            sa.Column("traffic_band", sa.String(length=24), nullable=False, index=True),
            sa.Column("remaining_distance_km", sa.Float(), nullable=False),
            sa.Column("baseline_eta_minutes", sa.Integer(), nullable=False),
            sa.Column("projected_eta_minutes", sa.Integer(), nullable=False),
            sa.Column("eta_drift_minutes", sa.Integer(), nullable=False),
            sa.Column("drift_pct", sa.Float(), nullable=False),
            sa.Column("sla_target_minutes", sa.Integer(), nullable=False),
            sa.Column("sla_risk_score", sa.Float(), nullable=False),
            sa.Column("sla_risk_level", sa.String(length=16), nullable=False, index=True),
            sa.Column("breach_predicted", sa.Boolean(), nullable=False, index=True),
            sa.Column("route_anomaly_flag", sa.Boolean(), nullable=False),
            sa.Column("computed_at", sa.DateTime(), nullable=False, index=True),
        )

    if not _table_exists(bind, "ft_safety_checklists"):
        op.create_table(
            "ft_safety_checklists",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("checklist_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.String(length=32), nullable=False, index=True),
            sa.Column(
                "technician_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "zone_id",
                sa.Integer(),
                sa.ForeignKey("ft_geofence_zones.id", ondelete="SET NULL"),
                nullable=True,
                index=True,
            ),
            sa.Column("appliance_category", sa.String(length=64), nullable=False),
            sa.Column("line_voltage_v", sa.Float(), nullable=False),
            sa.Column("neutral_earth_voltage_v", sa.Float(), nullable=False),
            sa.Column("earthing_status", sa.String(length=24), nullable=False, index=True),
            sa.Column("mcb_isolated", sa.Boolean(), nullable=False),
            sa.Column("ppe_insulated_gloves", sa.Boolean(), nullable=False),
            sa.Column("ppe_dielectric_boots", sa.Boolean(), nullable=False),
            sa.Column("leakage_current_ma", sa.Float(), nullable=False),
            sa.Column("refrigerant_leak_check_ok", sa.Boolean(), nullable=False),
            sa.Column("safety_score_pct", sa.Float(), nullable=False),
            sa.Column("passed", sa.Boolean(), nullable=False, index=True),
            sa.Column("failure_reasons", sa.Text(), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("technician_notes", sa.Text(), nullable=True),
            sa.Column(
                "audited_by_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
                index=True,
            ),
            sa.Column("audit_notes", sa.Text(), nullable=True),
            sa.Column("audited_at", sa.DateTime(), nullable=True),
            sa.Column("submitted_at", sa.DateTime(), nullable=False, index=True),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "ft_safety_checklists",
        "ft_eta_forecasts",
        "ft_checkin_pings",
        "ft_geofence_zones",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
