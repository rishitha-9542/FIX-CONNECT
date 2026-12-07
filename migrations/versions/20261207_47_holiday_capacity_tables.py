"""Add holiday capacity calendar events, standby rosters, zone quotas & slot reservation tables

Revision ID: 20261207_47
Revises: 20261207_46
Create Date: 2026-12-07 15:18:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_47"
down_revision = "20261207_46"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "hcap_calendar_events"):
        op.create_table(
            "hcap_calendar_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("event_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("event_name", sa.String(length=100), nullable=False),
            sa.Column("city_code", sa.String(length=24), nullable=False, index=True),
            sa.Column("event_date", sa.String(length=10), nullable=False, index=True),
            sa.Column("demand_factor", sa.Float(), nullable=False),
            sa.Column("overtime_bonus_inr", sa.Float(), nullable=False),
            sa.Column("is_blackout", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "hcap_standby_rosters"):
        op.create_table(
            "hcap_standby_rosters",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("roster_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("event_id", sa.Integer(), sa.ForeignKey("hcap_calendar_events.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("zone_code", sa.String(length=32), nullable=False),
            sa.Column("shift_window", sa.String(length=32), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "hcap_zone_quotas"):
        op.create_table(
            "hcap_zone_quotas",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("quota_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("event_id", sa.Integer(), sa.ForeignKey("hcap_calendar_events.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("zone_code", sa.String(length=32), nullable=False, index=True),
            sa.Column("max_bookings", sa.Integer(), nullable=False),
            sa.Column("booked_count", sa.Integer(), nullable=False),
            sa.Column("blackout_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "hcap_slot_reservations"):
        op.create_table(
            "hcap_slot_reservations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("reservation_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("quota_id", sa.Integer(), sa.ForeignKey("hcap_zone_quotas.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("booking_id", sa.Integer(), nullable=False, index=True),
            sa.Column("bonus_committed_inr", sa.Float(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "hcap_slot_reservations",
        "hcap_zone_quotas",
        "hcap_standby_rosters",
        "hcap_calendar_events",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
