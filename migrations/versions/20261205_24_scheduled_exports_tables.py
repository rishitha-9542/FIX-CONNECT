"""Add saved report filters, scheduled briefing jobs, and async export artifact tables

Revision ID: 20261205_24
Revises: 20261205_23
Create Date: 2026-12-04 17:47:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_24"
down_revision = "20261205_23"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "exp_saved_filters"):
        op.create_table(
            "exp_saved_filters",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("filter_code", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("name", sa.String(length=140), nullable=False),
            sa.Column("dataset_key", sa.String(length=30), nullable=False, index=True),
            sa.Column("filter_params_json", sa.Text(), nullable=False),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "exp_scheduled_jobs"):
        op.create_table(
            "exp_scheduled_jobs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("schedule_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("name", sa.String(length=140), nullable=False),
            sa.Column(
                "filter_id",
                sa.Integer(),
                sa.ForeignKey("exp_saved_filters.id", ondelete="RESTRICT"),
                nullable=False,
                index=True,
            ),
            sa.Column("cadence", sa.String(length=20), nullable=False, index=True),
            sa.Column("output_format", sa.String(length=24), nullable=False, index=True),
            sa.Column("recipients_json", sa.Text(), nullable=False),
            sa.Column("next_run_at", sa.DateTime(), nullable=False, index=True),
            sa.Column("last_run_at", sa.DateTime(), nullable=True),
            sa.Column("active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "exp_export_artifacts"):
        op.create_table(
            "exp_export_artifacts",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("job_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column(
                "schedule_id",
                sa.Integer(),
                sa.ForeignKey("exp_scheduled_jobs.id", ondelete="SET NULL"),
                nullable=True,
                index=True,
            ),
            sa.Column("dataset_key", sa.String(length=30), nullable=False, index=True),
            sa.Column("output_format", sa.String(length=24), nullable=False),
            sa.Column("row_count", sa.Integer(), nullable=False),
            sa.Column("file_size_bytes", sa.Integer(), nullable=False),
            sa.Column("content_sha256", sa.String(length=64), nullable=True),
            sa.Column("signed_token", sa.String(length=255), nullable=True, index=True),
            sa.Column("token_expires_at", sa.DateTime(), nullable=True),
            sa.Column("content_body", sa.Text(), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("requested_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
        )


def downgrade() -> None:
    for tbl in (
        "exp_export_artifacts",
        "exp_scheduled_jobs",
        "exp_saved_filters",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
