"""Add diagnostic knowledge symptom codes, fault hypotheses, field outcomes & tip tables

Revision ID: 20261207_51
Revises: 20261207_50
Create Date: 2026-12-07 15:35:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_51"
down_revision = "20261207_50"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "dkg_symptom_codes"):
        op.create_table(
            "dkg_symptom_codes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("symptom_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("device_category", sa.String(length=48), nullable=False, index=True),
            sa.Column("symptom_title", sa.String(length=120), nullable=False),
            sa.Column("severity_hint", sa.String(length=16), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dkg_fault_hypotheses"):
        op.create_table(
            "dkg_fault_hypotheses",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("fault_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("symptom_id", sa.Integer(), sa.ForeignKey("dkg_symptom_codes.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("root_cause", sa.String(length=160), nullable=False),
            sa.Column("recommended_part_sku", sa.String(length=40), nullable=False),
            sa.Column("estimated_labor_mins", sa.Integer(), nullable=False),
            sa.Column("confidence_prior", sa.Float(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dkg_field_outcomes"):
        op.create_table(
            "dkg_field_outcomes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("outcome_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.Integer(), nullable=False, index=True),
            sa.Column("fault_node_id", sa.Integer(), sa.ForeignKey("dkg_fault_hypotheses.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("actual_part_used", sa.String(length=40), nullable=False),
            sa.Column("first_time_fix", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dkg_troubleshooting_tips"):
        op.create_table(
            "dkg_troubleshooting_tips",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("tip_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("device_category", sa.String(length=48), nullable=False, index=True),
            sa.Column("tip_title", sa.String(length=120), nullable=False),
            sa.Column("safety_precaution", sa.String(length=200), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "dkg_troubleshooting_tips",
        "dkg_field_outcomes",
        "dkg_fault_hypotheses",
        "dkg_symptom_codes",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
