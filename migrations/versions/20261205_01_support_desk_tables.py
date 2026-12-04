"""Add omnichannel support desk ticketing, comment, canned macro, and audit tables

Revision ID: 20261205_01
Revises: 20261204_05
Create Date: 2026-12-04 13:30:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_01"
down_revision = "20261204_05"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "support_tickets"):
        op.create_table(
            "support_tickets",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("ticket_number", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column(
                "requester_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("requester_role", sa.String(length=20), nullable=False),
            sa.Column("booking_id", sa.String(length=40), nullable=True, index=True),
            sa.Column("channel", sa.String(length=30), nullable=False),
            sa.Column("category", sa.String(length=30), nullable=False, index=True),
            sa.Column("queue_name", sa.String(length=40), nullable=False, index=True),
            sa.Column("priority", sa.String(length=20), nullable=False, index=True),
            sa.Column("subject", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("status", sa.String(length=30), nullable=False, index=True),
            sa.Column(
                "assigned_agent_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
                index=True,
            ),
            sa.Column("first_response_due_at", sa.DateTime(), nullable=False),
            sa.Column("first_responded_at", sa.DateTime(), nullable=True),
            sa.Column("resolution_due_at", sa.DateTime(), nullable=False),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
            sa.Column("sla_paused_at", sa.DateTime(), nullable=True),
            sa.Column("sla_paused_seconds", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("sla_breached", sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
            sa.Column("reopen_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("csat_score", sa.Integer(), nullable=True),
            sa.Column("csat_feedback", sa.Text(), nullable=True),
            sa.Column("tags_json", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "support_ticket_comments"):
        op.create_table(
            "support_ticket_comments",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "ticket_id",
                sa.Integer(),
                sa.ForeignKey("support_tickets.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "author_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("author_role", sa.String(length=20), nullable=False),
            sa.Column("is_internal", sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("attachment_meta_json", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "support_canned_responses"):
        op.create_table(
            "support_canned_responses",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("macro_code", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("title", sa.String(length=150), nullable=False),
            sa.Column("category", sa.String(length=40), nullable=False, index=True),
            sa.Column("language", sa.String(length=10), nullable=False),
            sa.Column("template_body", sa.Text(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true(), index=True),
            sa.Column("usage_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column(
                "created_by_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "support_ticket_audit_events"):
        op.create_table(
            "support_ticket_audit_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "ticket_id",
                sa.Integer(),
                sa.ForeignKey("support_tickets.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("event_type", sa.String(length=60), nullable=False, index=True),
            sa.Column("old_value", sa.Text(), nullable=True),
            sa.Column("new_value", sa.Text(), nullable=True),
            sa.Column(
                "actor_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
                index=True,
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for table_name in (
        "support_ticket_audit_events",
        "support_canned_responses",
        "support_ticket_comments",
        "support_tickets",
    ):
        if _table_exists(bind, table_name):
            op.drop_table(table_name)
