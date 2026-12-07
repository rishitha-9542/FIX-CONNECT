"""Add customer health index tables

Revision ID: 20261207_73
Revises: 20261207_72
Create Date: 2026-12-07 18:40:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20261207_73"
down_revision = "20261207_72"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "chi_health_snapshots"):
        op.create_table(
            "chi_health_snapshots",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("snapshot_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("health_score", sa.Integer(), nullable=False),
            sa.Column("risk_tier", sa.String(length=24), nullable=False, index=True),
            sa.Column("cancellations_90d", sa.Integer(), nullable=False),
            sa.Column("nps_rating", sa.Integer(), nullable=False),
            sa.Column("evaluated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "chi_churn_signals"):
        op.create_table(
            "chi_churn_signals",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("signal_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("signal_type", sa.String(length=40), nullable=False),
            sa.Column("weight_penalty", sa.Integer(), nullable=False),
            sa.Column("recorded_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "chi_retention_offers"):
        op.create_table(
            "chi_retention_offers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("offer_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("snapshot_id", sa.Integer(), sa.ForeignKey("chi_health_snapshots.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("discount_pct", sa.Float(), nullable=False),
            sa.Column("waived_inspection_fee", sa.Boolean(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "chi_outcome_logs"):
        op.create_table(
            "chi_outcome_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("log_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("offer_id", sa.Integer(), sa.ForeignKey("chi_retention_offers.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("retained", sa.Boolean(), nullable=False),
            sa.Column("follow_up_booking_ref", sa.String(length=48), nullable=True),
            sa.Column("logged_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "chi_outcome_logs",
        "chi_retention_offers",
        "chi_churn_signals",
        "chi_health_snapshots",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
