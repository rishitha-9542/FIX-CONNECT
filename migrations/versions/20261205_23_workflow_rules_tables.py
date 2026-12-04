"""Add workflow rule definitions and execution run audit tables

Revision ID: 20261205_23
Revises: 20261205_22
Create Date: 2026-12-04 17:45:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_23"
down_revision = "20261205_22"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "wfl_rule_definitions"):
        op.create_table(
            "wfl_rule_definitions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rule_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("name", sa.String(length=120), nullable=False),
            sa.Column("trigger_event", sa.String(length=30), nullable=False, index=True),
            sa.Column("priority", sa.Integer(), nullable=False, index=True),
            sa.Column("condition_tree_json", sa.Text(), nullable=False),
            sa.Column("action_steps_json", sa.Text(), nullable=False),
            sa.Column("stop_on_match", sa.Boolean(), nullable=False),
            sa.Column("dry_run_only", sa.Boolean(), nullable=False),
            sa.Column("active", sa.Boolean(), nullable=False, index=True),
            sa.Column("execution_count", sa.Integer(), nullable=False),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "wfl_execution_runs"):
        op.create_table(
            "wfl_execution_runs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("run_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "rule_id",
                sa.Integer(),
                sa.ForeignKey("wfl_rule_definitions.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("trigger_event", sa.String(length=30), nullable=False, index=True),
            sa.Column("entity_ref", sa.String(length=80), nullable=False, index=True),
            sa.Column("input_payload_json", sa.Text(), nullable=False),
            sa.Column("matched", sa.Boolean(), nullable=False, index=True),
            sa.Column("dry_run", sa.Boolean(), nullable=False, index=True),
            sa.Column("actions_dispatched_json", sa.Text(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("duration_ms", sa.Integer(), nullable=False),
            sa.Column("executed_at", sa.DateTime(), nullable=False, index=True),
        )


def downgrade() -> None:
    for tbl in (
        "wfl_execution_runs",
        "wfl_rule_definitions",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
