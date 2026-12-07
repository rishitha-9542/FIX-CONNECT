"""Add appliance SOP service checklists, steps, executions & observation tables

Revision ID: 20261207_43
Revises: 20261207_42
Create Date: 2026-12-07 15:02:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_43"
down_revision = "20261207_42"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "chk_sop_templates"):
        op.create_table(
            "chk_sop_templates",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("template_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("device_category", sa.String(length=48), nullable=False, index=True),
            sa.Column("service_type", sa.String(length=32), nullable=False),
            sa.Column("title", sa.String(length=120), nullable=False),
            sa.Column("estimated_minutes", sa.Integer(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "chk_template_items"):
        op.create_table(
            "chk_template_items",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("template_id", sa.Integer(), sa.ForeignKey("chk_sop_templates.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("step_order", sa.Integer(), nullable=False),
            sa.Column("step_title", sa.String(length=140), nullable=False),
            sa.Column("is_critical_safety", sa.Boolean(), nullable=False),
            sa.Column("expected_reading_unit", sa.String(length=32), nullable=True),
        )

    if not _table_exists(bind, "chk_job_executions"):
        op.create_table(
            "chk_job_executions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("execution_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.Integer(), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("template_id", sa.Integer(), sa.ForeignKey("chk_sop_templates.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("completed_steps", sa.Integer(), nullable=False),
            sa.Column("total_steps", sa.Integer(), nullable=False),
            sa.Column("safety_passed", sa.Boolean(), nullable=False),
            sa.Column("customer_signoff_pin", sa.String(length=12), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "chk_step_observations"):
        op.create_table(
            "chk_step_observations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("execution_id", sa.Integer(), sa.ForeignKey("chk_job_executions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("step_id", sa.Integer(), sa.ForeignKey("chk_template_items.id", ondelete="CASCADE"), nullable=False),
            sa.Column("measured_value", sa.String(length=64), nullable=True),
            sa.Column("passed", sa.Boolean(), nullable=False),
            sa.Column("remarks", sa.String(length=200), nullable=True),
            sa.Column("recorded_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "chk_step_observations",
        "chk_job_executions",
        "chk_template_items",
        "chk_sop_templates",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
