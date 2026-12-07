"""Add appointment reminder cadence rules, jobs, confirmations & opt-out pref tables

Revision ID: 20261207_57
Revises: 20261207_56
Create Date: 2026-12-07 16:08:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_57"
down_revision = "20261207_56"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "arm_cadence_rules"):
        op.create_table(
            "arm_cadence_rules",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rule_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("offset_minutes", sa.Integer(), nullable=False),
            sa.Column("channel", sa.String(length=20), nullable=False),
            sa.Column("template_body", sa.String(length=240), nullable=False),
            sa.Column("respect_quiet_hours", sa.Boolean(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
        )

    if not _table_exists(bind, "arm_scheduled_jobs"):
        op.create_table(
            "arm_scheduled_jobs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("job_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.Integer(), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("rule_id", sa.Integer(), sa.ForeignKey("arm_cadence_rules.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("scheduled_hour_ist", sa.Integer(), nullable=False),
            sa.Column("channel_used", sa.String(length=20), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "arm_customer_responses"):
        op.create_table(
            "arm_customer_responses",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("resp_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("job_id", sa.Integer(), sa.ForeignKey("arm_scheduled_jobs.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("action", sa.String(length=32), nullable=False),
            sa.Column("recorded_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "arm_opt_out_prefs"):
        op.create_table(
            "arm_opt_out_prefs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, unique=True, index=True),
            sa.Column("whatsapp_opt_in", sa.Boolean(), nullable=False),
            sa.Column("sms_opt_in", sa.Boolean(), nullable=False),
            sa.Column("quiet_start_hour", sa.Integer(), nullable=False),
            sa.Column("quiet_end_hour", sa.Integer(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "arm_opt_out_prefs",
        "arm_customer_responses",
        "arm_scheduled_jobs",
        "arm_cadence_rules",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
