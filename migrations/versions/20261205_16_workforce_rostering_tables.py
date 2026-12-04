"""Add workforce shift assignments, leave/comp-off requests, and shift swap request tables

Revision ID: 20261205_16
Revises: 20261205_15
Create Date: 2026-12-04 16:19:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_16"
down_revision = "20261205_15"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "wf_shift_assignments"):
        op.create_table(
            "wf_shift_assignments",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("shift_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("shift_date", sa.Date(), nullable=False, index=True),
            sa.Column("slot", sa.String(length=24), nullable=False, index=True),
            sa.Column("zone_code", sa.String(length=60), nullable=False, index=True),
            sa.Column("is_holiday_shift", sa.Boolean(), nullable=False),
            sa.Column("overtime_multiplier", sa.Float(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("checked_in_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "wf_leave_compoff_requests"):
        op.create_table(
            "wf_leave_compoff_requests",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("request_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("request_type", sa.String(length=24), nullable=False, index=True),
            sa.Column("start_date", sa.Date(), nullable=False, index=True),
            sa.Column("end_date", sa.Date(), nullable=False),
            sa.Column("hours_or_days", sa.Float(), nullable=False),
            sa.Column("reason", sa.String(length=500), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("reviewed_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("reviewed_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "wf_shift_swap_requests"):
        op.create_table(
            "wf_shift_swap_requests",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("swap_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "shift_id",
                sa.Integer(),
                sa.ForeignKey("wf_shift_assignments.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("requesting_tech_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("target_tech_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("reason", sa.String(length=500), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
        )


def downgrade() -> None:
    for tbl in (
        "wf_shift_swap_requests",
        "wf_leave_compoff_requests",
        "wf_shift_assignments",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
