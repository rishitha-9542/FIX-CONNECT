"""Add live video triage tables

Revision ID: 20261207_78
Revises: 20261207_77
Create Date: 2026-12-09 09:45:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20261207_78"
down_revision = "20261207_77"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "lvt_triage_sessions"):
        op.create_table(
            "lvt_triage_sessions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("session_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("appliance_type", sa.String(length=32), nullable=False, index=True),
            sa.Column("symptom_summary", sa.String(length=280), nullable=False),
            sa.Column("media_stream_token", sa.String(length=80), nullable=False),
            sa.Column("booking_fee_inr", sa.Float(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "lvt_diagnostic_findings"):
        op.create_table(
            "lvt_diagnostic_findings",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("finding_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("session_id", sa.Integer(), sa.ForeignKey("lvt_triage_sessions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("probable_fault_code", sa.String(length=32), nullable=False),
            sa.Column("verdict", sa.String(length=32), nullable=False, index=True),
            sa.Column("inspection_cap_inr", sa.Float(), nullable=False),
            sa.Column("notes", sa.String(length=255), nullable=True),
            sa.Column("assessed_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "lvt_part_prestages"):
        op.create_table(
            "lvt_part_prestages",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("prestage_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("session_id", sa.Integer(), sa.ForeignKey("lvt_triage_sessions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("sku_code", sa.String(length=40), nullable=False, index=True),
            sa.Column("qty_reserved", sa.Integer(), nullable=False),
            sa.Column("unit_price_inr", sa.Float(), nullable=False),
            sa.Column("hub_code", sa.String(length=24), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "lvt_outcome_metrics"):
        op.create_table(
            "lvt_outcome_metrics",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("metric_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("session_id", sa.Integer(), sa.ForeignKey("lvt_triage_sessions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("first_visit_fixed", sa.Boolean(), nullable=False),
            sa.Column("visit_avoided", sa.Boolean(), nullable=False),
            sa.Column("customer_rating", sa.Integer(), nullable=False),
            sa.Column("recorded_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "lvt_outcome_metrics",
        "lvt_part_prestages",
        "lvt_diagnostic_findings",
        "lvt_triage_sessions",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
