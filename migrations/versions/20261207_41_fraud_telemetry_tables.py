"""Add fraud telemetry velocity rules, anomaly signals, device fingerprints & payout hold tables

Revision ID: 20261207_41
Revises: 20261207_40
Create Date: 2026-12-07 14:54:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_41"
down_revision = "20261207_40"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "frd_velocity_rules"):
        op.create_table(
            "frd_velocity_rules",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rule_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("entity_scope", sa.String(length=24), nullable=False, index=True),
            sa.Column("metric_name", sa.String(length=64), nullable=False),
            sa.Column("max_events_per_hour", sa.Integer(), nullable=False),
            sa.Column("risk_weight", sa.Float(), nullable=False),
            sa.Column("action_on_breach", sa.String(length=24), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "frd_anomaly_signals"):
        op.create_table(
            "frd_anomaly_signals",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("signal_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("entity_type", sa.String(length=24), nullable=False, index=True),
            sa.Column("entity_id", sa.Integer(), nullable=False, index=True),
            sa.Column("signal_code", sa.String(length=48), nullable=False, index=True),
            sa.Column("severity_score", sa.Float(), nullable=False),
            sa.Column("evidence_json", sa.Text(), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "frd_device_fingerprints"):
        op.create_table(
            "frd_device_fingerprints",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("fingerprint_hash", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("user_id", sa.Integer(), nullable=False, index=True),
            sa.Column("ip_prefix", sa.String(length=48), nullable=False),
            sa.Column("user_agent_family", sa.String(length=48), nullable=False),
            sa.Column("is_blocked", sa.Boolean(), nullable=False, index=True),
            sa.Column("seen_count", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "frd_payout_holds"):
        op.create_table(
            "frd_payout_holds",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("hold_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("amount_inr", sa.Float(), nullable=False),
            sa.Column("reason", sa.String(length=200), nullable=False),
            sa.Column("signal_id", sa.Integer(), sa.ForeignKey("frd_anomaly_signals.id", ondelete="SET NULL"), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "frd_payout_holds",
        "frd_device_fingerprints",
        "frd_anomaly_signals",
        "frd_velocity_rules",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
