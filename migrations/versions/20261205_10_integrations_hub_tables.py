"""Add partner integration clients, webhooks, delivery logs, and ERP sync job tables

Revision ID: 20261205_10
Revises: 20261205_09
Create Date: 2026-12-04 15:02:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_10"
down_revision = "20261205_09"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "hub_partner_clients"):
        op.create_table(
            "hub_partner_clients",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("client_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("partner_name", sa.String(length=120), nullable=False),
            sa.Column("partner_type", sa.String(length=30), nullable=False, index=True),
            sa.Column("key_prefix", sa.String(length=20), nullable=False, index=True),
            sa.Column("key_hash", sa.String(length=64), nullable=False, unique=True),
            sa.Column("scopes_json", sa.Text(), nullable=False),
            sa.Column("rate_limit_per_min", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("expires_at", sa.DateTime(), nullable=True),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "hub_webhook_endpoints"):
        op.create_table(
            "hub_webhook_endpoints",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("endpoint_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "client_id",
                sa.Integer(),
                sa.ForeignKey("hub_partner_clients.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("target_url", sa.String(length=255), nullable=False),
            sa.Column("signing_secret_hash", sa.String(length=64), nullable=False),
            sa.Column("signing_secret_preview", sa.String(length=24), nullable=False),
            sa.Column("subscribed_events_json", sa.Text(), nullable=False),
            sa.Column("max_retries", sa.Integer(), nullable=False),
            sa.Column("active", sa.Boolean(), nullable=False),
            sa.Column("consecutive_failures", sa.Integer(), nullable=False),
            sa.Column("circuit_open_until", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "hub_webhook_deliveries"):
        op.create_table(
            "hub_webhook_deliveries",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("delivery_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "endpoint_id",
                sa.Integer(),
                sa.ForeignKey("hub_webhook_endpoints.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("event_type", sa.String(length=40), nullable=False, index=True),
            sa.Column("idempotency_key", sa.String(length=80), nullable=False, unique=True, index=True),
            sa.Column("payload_json", sa.Text(), nullable=False),
            sa.Column("hmac_signature", sa.String(length=128), nullable=False),
            sa.Column("attempt_count", sa.Integer(), nullable=False),
            sa.Column("http_status", sa.Integer(), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("next_retry_at", sa.DateTime(), nullable=True),
            sa.Column("delivered_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "hub_erp_sync_jobs"):
        op.create_table(
            "hub_erp_sync_jobs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("sync_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("erp_target", sa.String(length=30), nullable=False, index=True),
            sa.Column("sync_direction", sa.String(length=30), nullable=False),
            sa.Column("entity_type", sa.String(length=40), nullable=False),
            sa.Column("entity_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("payload_format", sa.String(length=24), nullable=False),
            sa.Column("formatted_payload", sa.Text(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("external_doc_id", sa.String(length=80), nullable=True),
            sa.Column("error_details", sa.Text(), nullable=True),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("synced_at", sa.DateTime(), nullable=True),
        )


def downgrade() -> None:
    for tbl in (
        "hub_erp_sync_jobs",
        "hub_webhook_deliveries",
        "hub_webhook_endpoints",
        "hub_partner_clients",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
