"""Add support call QA rubrics, call audits, coaching actions & calibration tables

Revision ID: 20261207_67
Revises: 20261207_66
Create Date: 2026-12-07 17:58:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_67"
down_revision = "20261207_66"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "cqa_qa_rubrics"):
        op.create_table(
            "cqa_qa_rubrics",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rubric_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("title", sa.String(length=100), nullable=False),
            sa.Column("empathy_weight", sa.Float(), nullable=False),
            sa.Column("policy_accuracy_weight", sa.Float(), nullable=False),
            sa.Column("resolution_weight", sa.Float(), nullable=False),
            sa.Column("passing_score", sa.Float(), nullable=False),
        )

    if not _table_exists(bind, "cqa_call_audits"):
        op.create_table(
            "cqa_call_audits",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("audit_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("rubric_id", sa.Integer(), sa.ForeignKey("cqa_qa_rubrics.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("agent_id", sa.Integer(), nullable=False, index=True),
            sa.Column("ticket_ref", sa.String(length=48), nullable=False),
            sa.Column("empathy_score", sa.Float(), nullable=False),
            sa.Column("policy_score", sa.Float(), nullable=False),
            sa.Column("resolution_score", sa.Float(), nullable=False),
            sa.Column("weighted_score", sa.Float(), nullable=False),
            sa.Column("passed", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cqa_coaching_actions"):
        op.create_table(
            "cqa_coaching_actions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("action_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("audit_id", sa.Integer(), sa.ForeignKey("cqa_call_audits.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("agent_id", sa.Integer(), nullable=False, index=True),
            sa.Column("focus_area", sa.String(length=140), nullable=False),
            sa.Column("completed", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cqa_calibration_sessions"):
        op.create_table(
            "cqa_calibration_sessions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("session_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("reviewer_a_score", sa.Float(), nullable=False),
            sa.Column("reviewer_b_score", sa.Float(), nullable=False),
            sa.Column("variance_points", sa.Float(), nullable=False),
            sa.Column("calibrated", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "cqa_calibration_sessions",
        "cqa_coaching_actions",
        "cqa_call_audits",
        "cqa_qa_rubrics",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
