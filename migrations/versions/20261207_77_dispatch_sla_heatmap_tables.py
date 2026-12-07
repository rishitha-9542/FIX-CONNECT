"""Add dispatch SLA heatmap tables

Revision ID: 20261207_77
Revises: 20261207_76
Create Date: 2026-12-07 19:05:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20261207_77"
down_revision = "20261207_76"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "dsh_zone_buckets"):
        op.create_table(
            "dsh_zone_buckets",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("bucket_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("pincode", sa.String(length=12), nullable=False, index=True),
            sa.Column("hour_slot", sa.String(length=16), nullable=False),
            sa.Column("avg_dispatch_mins", sa.Float(), nullable=False),
            sa.Column("sla_target_mins", sa.Float(), nullable=False),
            sa.Column("breach_level", sa.String(length=16), nullable=False, index=True),
            sa.Column("recorded_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dsh_latency_samples"):
        op.create_table(
            "dsh_latency_samples",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("sample_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("bucket_id", sa.Integer(), sa.ForeignKey("dsh_zone_buckets.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("booking_ref", sa.String(length=48), nullable=False),
            sa.Column("dispatch_mins", sa.Float(), nullable=False),
            sa.Column("captured_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dsh_zone_alerts"):
        op.create_table(
            "dsh_zone_alerts",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("alert_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("bucket_id", sa.Integer(), sa.ForeignKey("dsh_zone_buckets.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("pincode", sa.String(length=12), nullable=False, index=True),
            sa.Column("severity", sa.String(length=16), nullable=False),
            sa.Column("message", sa.String(length=180), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dsh_shift_reallocs"):
        op.create_table(
            "dsh_shift_reallocs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("order_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("alert_id", sa.Integer(), sa.ForeignKey("dsh_zone_alerts.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("from_pincode", sa.String(length=12), nullable=False),
            sa.Column("to_pincode", sa.String(length=12), nullable=False),
            sa.Column("tech_count", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "dsh_shift_reallocs",
        "dsh_zone_alerts",
        "dsh_latency_samples",
        "dsh_zone_buckets",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
