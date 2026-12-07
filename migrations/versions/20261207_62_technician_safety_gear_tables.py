"""Add technician PPE gear kits, safety inspections, calibrations & lockout tables

Revision ID: 20261207_62
Revises: 20261207_61
Create Date: 2026-12-07 17:30:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_62"
down_revision = "20261207_61"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "tsg_gear_kits"):
        op.create_table(
            "tsg_gear_kits",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("kit_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("insulated_gloves_grade", sa.String(length=24), nullable=False),
            sa.Column("voltage_tester_serial", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("calibration_expiry", sa.String(length=10), nullable=False, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "tsg_inspections"):
        op.create_table(
            "tsg_inspections",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("inspect_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("kit_id", sa.Integer(), sa.ForeignKey("tsg_gear_kits.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("gloves_intact", sa.Boolean(), nullable=False),
            sa.Column("boots_compliant", sa.Boolean(), nullable=False),
            sa.Column("tester_reading_ok", sa.Boolean(), nullable=False),
            sa.Column("passed", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "tsg_calibration_logs"):
        op.create_table(
            "tsg_calibration_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("cal_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("kit_id", sa.Integer(), sa.ForeignKey("tsg_gear_kits.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("lab_name", sa.String(length=80), nullable=False),
            sa.Column("new_expiry_date", sa.String(length=10), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "tsg_safety_lockouts"):
        op.create_table(
            "tsg_safety_lockouts",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("lock_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("reason", sa.String(length=160), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "tsg_safety_lockouts",
        "tsg_calibration_logs",
        "tsg_inspections",
        "tsg_gear_kits",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
