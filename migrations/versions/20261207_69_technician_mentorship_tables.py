"""Add technician mentorship tables

Revision ID: 20261207_69
Revises: 20261207_68
Create Date: 2026-12-07 18:15:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20261207_69"
down_revision = "20261207_68"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "tm_pairings"):
        op.create_table(
            "tm_pairings",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("pairing_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("mentor_tech_id", sa.Integer(), nullable=False, index=True),
            sa.Column("apprentice_tech_id", sa.Integer(), nullable=False, index=True),
            sa.Column("appliance_track", sa.String(length=32), nullable=False),
            sa.Column("target_sessions", sa.Integer(), nullable=False),
            sa.Column("completed_sessions", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "tm_shadow_sessions"):
        op.create_table(
            "tm_shadow_sessions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("session_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("pairing_id", sa.Integer(), sa.ForeignKey("tm_pairings.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("booking_ref", sa.String(length=48), nullable=False),
            sa.Column("mentor_score", sa.Integer(), nullable=False),
            sa.Column("safety_passed", sa.Boolean(), nullable=False),
            sa.Column("notes", sa.String(length=255), nullable=True),
            sa.Column("recorded_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "tm_readiness_scores"):
        op.create_table(
            "tm_readiness_scores",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("pairing_id", sa.Integer(), sa.ForeignKey("tm_pairings.id", ondelete="CASCADE"), nullable=False, unique=True, index=True),
            sa.Column("avg_mentor_score", sa.Float(), nullable=False),
            sa.Column("sessions_count", sa.Integer(), nullable=False),
            sa.Column("ready_for_solo", sa.Boolean(), nullable=False),
            sa.Column("evaluated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "tm_mentor_stipends"):
        op.create_table(
            "tm_mentor_stipends",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("stipend_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("pairing_id", sa.Integer(), sa.ForeignKey("tm_pairings.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("mentor_tech_id", sa.Integer(), nullable=False, index=True),
            sa.Column("stipend_inr", sa.Float(), nullable=False),
            sa.Column("milestone_label", sa.String(length=80), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "tm_mentor_stipends",
        "tm_readiness_scores",
        "tm_shadow_sessions",
        "tm_pairings",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
