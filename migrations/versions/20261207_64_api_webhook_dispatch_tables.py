"""Add partner webhook endpoints, delivery jobs, attempt traces & replay audit tables

Revision ID: 20261207_64
Revises: 20261207_63
Create Date: 2026-12-07 17:38:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_64"
down_revision = "20261207_63"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "whk_endpoints"):
        op.create_table(
            "whk_endpoints",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("endpoint_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("partner_name", sa.String(length=80), nullable=False),
            sa.Column("target_url", sa.String(length=200), nullable=False),
            sa.Column("event_topic", sa.String(length=48), nullable=False, index=True),
            sa.Column("signing_secret", sa.String(length=64), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "whk_delivery_events"):
        op.create_table(
            "whk_delivery_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("delivery_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("endpoint_id", sa.Integer(), sa.ForeignKey("whk_endpoints.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("event_topic", sa.String(length=48), nullable=False),
            sa.Column("payload_json", sa.Text(), nullable=False),
            sa.Column("hmac_signature", sa.String(length=80), nullable=False),
            sa.Column("attempt_count", sa.Integer(), nullable=False),
            sa.Column("next_retry_seconds", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "whk_attempt_logs"):
        op.create_table(
            "whk_attempt_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("trace_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("delivery_id", sa.Integer(), sa.ForeignKey("whk_delivery_events.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("http_status", sa.Integer(), nullable=False),
            sa.Column("latency_ms", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "whk_replay_requests"):
        op.create_table(
            "whk_replay_requests",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("replay_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("delivery_id", sa.Integer(), sa.ForeignKey("whk_delivery_events.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("requested_by_admin_id", sa.Integer(), nullable=False),
            sa.Column("outcome", sa.String(length=32), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "whk_replay_requests",
        "whk_attempt_logs",
        "whk_delivery_events",
        "whk_endpoints",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
