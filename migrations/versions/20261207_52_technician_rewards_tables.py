"""Add technician reward milestone tiers, badges, bonus payouts & streak snapshot tables

Revision ID: 20261207_52
Revises: 20261207_51
Create Date: 2026-12-07 15:43:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_52"
down_revision = "20261207_51"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "trw_milestone_tiers"):
        op.create_table(
            "trw_milestone_tiers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("tier_code", sa.String(length=32), nullable=False, unique=True, index=True),
            sa.Column("title", sa.String(length=80), nullable=False),
            sa.Column("min_monthly_jobs", sa.Integer(), nullable=False),
            sa.Column("min_avg_rating", sa.Float(), nullable=False),
            sa.Column("max_rework_rate_pct", sa.Float(), nullable=False),
            sa.Column("bonus_inr", sa.Float(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "trw_technician_badges"):
        op.create_table(
            "trw_technician_badges",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("award_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("badge_code", sa.String(length=40), nullable=False),
            sa.Column("badge_label", sa.String(length=80), nullable=False),
            sa.Column("points_awarded", sa.Integer(), nullable=False),
            sa.Column("awarded_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "trw_bonus_payouts"):
        op.create_table(
            "trw_bonus_payouts",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("payout_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("tier_id", sa.Integer(), sa.ForeignKey("trw_milestone_tiers.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("month_tag", sa.String(length=7), nullable=False, index=True),
            sa.Column("bonus_inr", sa.Float(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "trw_streak_snapshots"):
        op.create_table(
            "trw_streak_snapshots",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("streak_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("month_tag", sa.String(length=7), nullable=False, index=True),
            sa.Column("completed_jobs", sa.Integer(), nullable=False),
            sa.Column("avg_rating", sa.Float(), nullable=False),
            sa.Column("rework_rate_pct", sa.Float(), nullable=False),
            sa.Column("streak_days", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "trw_streak_snapshots",
        "trw_bonus_payouts",
        "trw_technician_badges",
        "trw_milestone_tiers",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
