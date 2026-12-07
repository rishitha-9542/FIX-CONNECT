"""Add SRE SLO definitions, circuit breakers, backup verification runs & incident runbooks tables

Revision ID: 20261207_35
Revises: 20261207_34
Create Date: 2026-12-07 12:00:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_35"
down_revision = "20261207_34"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "dr_slo_definitions"):
        op.create_table(
            "dr_slo_definitions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("slo_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("service_name", sa.String(length=80), nullable=False, index=True),
            sa.Column("target_availability_pct", sa.Float(), nullable=False),
            sa.Column("rolling_window_days", sa.Integer(), nullable=False),
            sa.Column("total_requests", sa.Integer(), nullable=False),
            sa.Column("failed_requests", sa.Integer(), nullable=False),
            sa.Column("error_budget_remaining_pct", sa.Float(), nullable=False),
            sa.Column("burn_rate", sa.Float(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dr_circuit_breakers"):
        op.create_table(
            "dr_circuit_breakers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("subsystem_key", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("failure_threshold", sa.Integer(), nullable=False),
            sa.Column("consecutive_failures", sa.Integer(), nullable=False),
            sa.Column("cooldown_seconds", sa.Integer(), nullable=False),
            sa.Column("state", sa.String(length=16), nullable=False, index=True),
            sa.Column("last_tripped_at", sa.DateTime(), nullable=True),
            sa.Column("trip_count", sa.Integer(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dr_backup_runs"):
        op.create_table(
            "dr_backup_runs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("backup_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("storage_target", sa.String(length=120), nullable=False),
            sa.Column("sha256_checksum", sa.String(length=64), nullable=False),
            sa.Column("size_mb", sa.Float(), nullable=False),
            sa.Column("restore_duration_sec", sa.Float(), nullable=False),
            sa.Column("rpo_target_min", sa.Integer(), nullable=False),
            sa.Column("rto_target_min", sa.Integer(), nullable=False),
            sa.Column("verification_status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dr_incident_runbooks"):
        op.create_table(
            "dr_incident_runbooks",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("runbook_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("title", sa.String(length=160), nullable=False),
            sa.Column("severity", sa.String(length=16), nullable=False, index=True),
            sa.Column("subsystem_key", sa.String(length=64), nullable=False),
            sa.Column("remediation_steps_json", sa.Text(), nullable=False),
            sa.Column("execution_count", sa.Integer(), nullable=False),
            sa.Column("last_executed_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in ("dr_incident_runbooks", "dr_backup_runs", "dr_circuit_breakers", "dr_slo_definitions"):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
