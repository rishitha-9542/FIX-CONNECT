"""Add digital warranty cards tables

Revision ID: 20261207_70
Revises: 20261207_69
Create Date: 2026-12-07 18:22:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20261207_70"
down_revision = "20261207_69"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "dwc_passcards"):
        op.create_table(
            "dwc_passcards",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("card_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("serial_number", sa.String(length=64), nullable=False, index=True),
            sa.Column("appliance_type", sa.String(length=32), nullable=False),
            sa.Column("owner_user_id", sa.Integer(), nullable=False, index=True),
            sa.Column("coverage_months", sa.Integer(), nullable=False),
            sa.Column("qr_token", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("issued_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dwc_transfer_logs"):
        op.create_table(
            "dwc_transfer_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("transfer_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("card_id", sa.Integer(), sa.ForeignKey("dwc_passcards.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("from_user_id", sa.Integer(), nullable=False),
            sa.Column("to_user_id", sa.Integer(), nullable=False),
            sa.Column("transferred_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dwc_preclaim_checks"):
        op.create_table(
            "dwc_preclaim_checks",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("check_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("card_id", sa.Integer(), sa.ForeignKey("dwc_passcards.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("booking_ref", sa.String(length=48), nullable=False),
            sa.Column("is_eligible", sa.Boolean(), nullable=False),
            sa.Column("reason", sa.String(length=120), nullable=False),
            sa.Column("checked_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dwc_coverage_perks"):
        op.create_table(
            "dwc_coverage_perks",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("card_id", sa.Integer(), sa.ForeignKey("dwc_passcards.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("perk_code", sa.String(length=40), nullable=False),
            sa.Column("remaining_claims", sa.Integer(), nullable=False),
            sa.Column("inspection_cap_inr", sa.Float(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "dwc_coverage_perks",
        "dwc_preclaim_checks",
        "dwc_transfer_logs",
        "dwc_passcards",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
