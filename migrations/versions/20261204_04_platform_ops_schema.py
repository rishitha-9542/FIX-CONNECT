"""Add operational SLA monitor and fraud watchdog tables plus performance indexes

Revision ID: 20261204_04
Revises: 20261204_03
Create Date: 2026-12-04 09:25:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261204_04"
down_revision = "20261204_03"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def _index_exists(bind, table_name: str, index_name: str) -> bool:
    if not _table_exists(bind, table_name):
        return False
    indexes = sa.inspect(bind).get_indexes(table_name)
    return any(idx.get("name") == index_name for idx in indexes)


def _ensure_index(bind, table_name: str, index_name: str, columns: list[str]) -> None:
    if _table_exists(bind, table_name) and not _index_exists(bind, table_name, index_name):
        op.create_index(index_name, table_name, columns, unique=False)


def _drop_index_if_exists(bind, table_name: str, index_name: str) -> None:
    if _index_exists(bind, table_name, index_name):
        op.drop_index(index_name, table_name=table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "sla_monitor_incidents"):
        op.create_table(
            "sla_monitor_incidents",
            sa.Column("id", sa.String(length=32), primary_key=True),
            sa.Column("booking_id", sa.String(length=20), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("breach_type", sa.String(length=40), nullable=False),
            sa.Column("delay_minutes", sa.Integer(), nullable=False),
            sa.Column("is_sla_breach", sa.Boolean(), nullable=False, index=True),
            sa.Column("penalty_applied", sa.Integer(), nullable=False),
            sa.Column("voucher_amount", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "fraud_watchdog_incidents"):
        op.create_table(
            "fraud_watchdog_incidents",
            sa.Column("id", sa.String(length=32), primary_key=True),
            sa.Column("risk_level", sa.String(length=24), nullable=False, index=True),
            sa.Column("rule_triggered", sa.String(length=64), nullable=False, index=True),
            sa.Column("actor_id", sa.String(length=32), nullable=False),
            sa.Column("actor_role", sa.String(length=24), nullable=False),
            sa.Column("booking_id", sa.String(length=20), nullable=True, index=True),
            sa.Column("action_taken", sa.String(length=64), nullable=False),
            sa.Column("details_json", sa.Text(), nullable=False),
            sa.Column("review_status", sa.String(length=24), nullable=False, index=True),
            sa.Column("reviewed_by_admin_id", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    # Composite operational lookup indexes for core tables when present
    _ensure_index(bind, "bookings", "ix_bookings_status_booking_date", ["status", "booking_date"])
    _ensure_index(bind, "notifications", "ix_notifications_user_read_state", ["user_id", "is_read"])
    _ensure_index(bind, "activity_logs", "ix_activity_logs_action_entity", ["action", "entity_type"])


def downgrade() -> None:
    bind = op.get_bind()
    _drop_index_if_exists(bind, "activity_logs", "ix_activity_logs_action_entity")
    _drop_index_if_exists(bind, "notifications", "ix_notifications_user_read_state")
    _drop_index_if_exists(bind, "bookings", "ix_bookings_status_booking_date")

    if _table_exists(bind, "fraud_watchdog_incidents"):
        op.drop_table("fraud_watchdog_incidents")
    if _table_exists(bind, "sla_monitor_incidents"):
        op.drop_table("sla_monitor_incidents")
