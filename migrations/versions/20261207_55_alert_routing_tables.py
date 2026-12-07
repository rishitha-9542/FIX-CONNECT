"""Add alert routing policies, on-call shifts, incidents & paging delivery tables

Revision ID: 20261207_55
Revises: 20261207_54
Create Date: 2026-12-07 15:56:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_55"
down_revision = "20261207_54"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "alr_routing_policies"):
        op.create_table(
            "alr_routing_policies",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("policy_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("service_domain", sa.String(length=48), nullable=False, index=True),
            sa.Column("severity", sa.String(length=12), nullable=False),
            sa.Column("primary_channel", sa.String(length=24), nullable=False),
            sa.Column("ack_timeout_mins", sa.Integer(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "alr_oncall_shifts"):
        op.create_table(
            "alr_oncall_shifts",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("shift_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("service_domain", sa.String(length=48), nullable=False, index=True),
            sa.Column("engineer_name", sa.String(length=80), nullable=False),
            sa.Column("engineer_contact", sa.String(length=80), nullable=False),
            sa.Column("shift_date", sa.String(length=10), nullable=False, index=True),
            sa.Column("is_active", sa.Boolean(), nullable=False),
        )

    if not _table_exists(bind, "alr_incidents"):
        op.create_table(
            "alr_incidents",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("incident_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("policy_id", sa.Integer(), sa.ForeignKey("alr_routing_policies.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("summary", sa.String(length=200), nullable=False),
            sa.Column("severity", sa.String(length=12), nullable=False, index=True),
            sa.Column("assigned_engineer", sa.String(length=80), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "alr_paging_deliveries"):
        op.create_table(
            "alr_paging_deliveries",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("page_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("incident_id", sa.Integer(), sa.ForeignKey("alr_incidents.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("channel", sa.String(length=24), nullable=False),
            sa.Column("target", sa.String(length=80), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False),
            sa.Column("sent_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "alr_paging_deliveries",
        "alr_incidents",
        "alr_oncall_shifts",
        "alr_routing_policies",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
