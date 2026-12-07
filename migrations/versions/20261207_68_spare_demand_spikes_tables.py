"""Add weather demand spike signals, buffer overrides, emergency PO & save log tables

Revision ID: 20261207_68
Revises: 20261207_67
Create Date: 2026-12-07 18:04:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_68"
down_revision = "20261207_67"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "sds_weather_triggers"):
        op.create_table(
            "sds_weather_triggers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("signal_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("city_code", sa.String(length=24), nullable=False, index=True),
            sa.Column("condition_type", sa.String(length=32), nullable=False),
            sa.Column("severity_multiplier", sa.Float(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sds_buffer_overrides"):
        op.create_table(
            "sds_buffer_overrides",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("override_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("signal_id", sa.Integer(), sa.ForeignKey("sds_weather_triggers.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("sku_code", sa.String(length=40), nullable=False, index=True),
            sa.Column("base_buffer_qty", sa.Integer(), nullable=False),
            sa.Column("boosted_buffer_qty", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sds_emergency_pos"):
        op.create_table(
            "sds_emergency_pos",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("trigger_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("override_id", sa.Integer(), sa.ForeignKey("sds_buffer_overrides.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("sku_code", sa.String(length=40), nullable=False),
            sa.Column("qty_ordered", sa.Integer(), nullable=False),
            sa.Column("estimated_cost_inr", sa.Float(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sds_stockout_saves"):
        op.create_table(
            "sds_stockout_saves",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("save_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("city_code", sa.String(length=24), nullable=False, index=True),
            sa.Column("sku_code", sa.String(length=40), nullable=False),
            sa.Column("bookings_protected", sa.Integer(), nullable=False),
            sa.Column("recorded_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "sds_stockout_saves",
        "sds_emergency_pos",
        "sds_buffer_overrides",
        "sds_weather_triggers",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
