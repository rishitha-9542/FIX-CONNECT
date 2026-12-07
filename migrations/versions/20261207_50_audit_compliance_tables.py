"""Add DPDP audit compliance retention policies, consent receipts, DSAR & purge log tables

Revision ID: 20261207_50
Revises: 20261207_49
Create Date: 2026-12-07 15:30:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_50"
down_revision = "20261207_49"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "aud_retention_policies"):
        op.create_table(
            "aud_retention_policies",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("policy_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("data_category", sa.String(length=48), nullable=False, index=True),
            sa.Column("retention_days", sa.Integer(), nullable=False),
            sa.Column("purge_action", sa.String(length=24), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "aud_consent_receipts"):
        op.create_table(
            "aud_consent_receipts",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("consent_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("user_id", sa.Integer(), nullable=False, index=True),
            sa.Column("purpose_code", sa.String(length=48), nullable=False, index=True),
            sa.Column("granted", sa.Boolean(), nullable=False),
            sa.Column("version_tag", sa.String(length=24), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "aud_dsar_requests"):
        op.create_table(
            "aud_dsar_requests",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("request_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("user_id", sa.Integer(), nullable=False, index=True),
            sa.Column("request_type", sa.String(length=24), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "aud_purge_executions"):
        op.create_table(
            "aud_purge_executions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("purge_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("policy_id", sa.Integer(), sa.ForeignKey("aud_retention_policies.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("records_redacted", sa.Integer(), nullable=False),
            sa.Column("executed_by_admin_id", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "aud_purge_executions",
        "aud_dsar_requests",
        "aud_consent_receipts",
        "aud_retention_policies",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
