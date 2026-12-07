"""Add technician fleet vehicles, service logs, EV charge sessions & compliance alerts

Revision ID: 20261207_46
Revises: 20261207_45
Create Date: 2026-12-07 15:14:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_46"
down_revision = "20261207_45"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "flt_vehicles"):
        op.create_table(
            "flt_vehicles",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("vehicle_reg", sa.String(length=24), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("vehicle_type", sa.String(length=24), nullable=False),
            sa.Column("odometer_km", sa.Integer(), nullable=False),
            sa.Column("insurance_expiry", sa.String(length=10), nullable=False, index=True),
            sa.Column("puc_expiry", sa.String(length=10), nullable=False),
            sa.Column("compliance_status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "flt_service_logs"):
        op.create_table(
            "flt_service_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("service_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("vehicle_id", sa.Integer(), sa.ForeignKey("flt_vehicles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("service_type", sa.String(length=32), nullable=False),
            sa.Column("odometer_at_service_km", sa.Integer(), nullable=False),
            sa.Column("cost_inr", sa.Float(), nullable=False),
            sa.Column("next_due_km", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "flt_ev_charge_sessions"):
        op.create_table(
            "flt_ev_charge_sessions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("session_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("vehicle_id", sa.Integer(), sa.ForeignKey("flt_vehicles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("kwh_consumed", sa.Float(), nullable=False),
            sa.Column("reimbursable_inr", sa.Float(), nullable=False),
            sa.Column("approved", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "flt_compliance_alerts"):
        op.create_table(
            "flt_compliance_alerts",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("alert_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("vehicle_id", sa.Integer(), sa.ForeignKey("flt_vehicles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("alert_code", sa.String(length=40), nullable=False),
            sa.Column("due_date", sa.String(length=10), nullable=False),
            sa.Column("resolved", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "flt_compliance_alerts",
        "flt_ev_charge_sessions",
        "flt_service_logs",
        "flt_vehicles",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
