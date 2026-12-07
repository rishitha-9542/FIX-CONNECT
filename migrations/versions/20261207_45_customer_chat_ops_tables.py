"""Add customer chat ops canned replies, threads, messages & SLA escalation tables

Revision ID: 20261207_45
Revises: 20261207_44
Create Date: 2026-12-07 15:10:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_45"
down_revision = "20261207_44"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "cco_canned_replies"):
        op.create_table(
            "cco_canned_replies",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("reply_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("category", sa.String(length=32), nullable=False, index=True),
            sa.Column("title", sa.String(length=100), nullable=False),
            sa.Column("body_template", sa.Text(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cco_support_threads"):
        op.create_table(
            "cco_support_threads",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("thread_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.Integer(), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("assigned_agent_id", sa.Integer(), nullable=True),
            sa.Column("priority", sa.String(length=16), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cco_thread_messages"):
        op.create_table(
            "cco_thread_messages",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("message_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("thread_id", sa.Integer(), sa.ForeignKey("cco_support_threads.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("sender_role", sa.String(length=24), nullable=False),
            sa.Column("sender_id", sa.Integer(), nullable=False),
            sa.Column("body_text", sa.Text(), nullable=False),
            sa.Column("redacted_pii", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cco_sla_escalations"):
        op.create_table(
            "cco_sla_escalations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("escalation_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("thread_id", sa.Integer(), sa.ForeignKey("cco_support_threads.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("trigger_reason", sa.String(length=160), nullable=False),
            sa.Column("escalated_to_role", sa.String(length=32), nullable=False),
            sa.Column("acknowledged", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "cco_sla_escalations",
        "cco_thread_messages",
        "cco_support_threads",
        "cco_canned_replies",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
