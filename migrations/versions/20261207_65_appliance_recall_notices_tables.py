"""Add OEM appliance recall bulletins, affected assets, dispatches & claim tables

Revision ID: 20261207_65
Revises: 20261207_64
Create Date: 2026-12-07 17:44:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_65"
down_revision = "20261207_64"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "rec_oem_bulletins"):
        op.create_table(
            "rec_oem_bulletins",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("bulletin_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("manufacturer", sa.String(length=64), nullable=False, index=True),
            sa.Column("device_category", sa.String(length=48), nullable=False, index=True),
            sa.Column("model_pattern", sa.String(length=64), nullable=False),
            sa.Column("serial_prefix", sa.String(length=24), nullable=False),
            sa.Column("defect_hazard", sa.String(length=160), nullable=False),
            sa.Column("zero_fee_remedy", sa.Boolean(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "rec_affected_assets"):
        op.create_table(
            "rec_affected_assets",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("match_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("bulletin_id", sa.Integer(), sa.ForeignKey("rec_oem_bulletins.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("serial_number", sa.String(length=64), nullable=False, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "rec_campaign_dispatches"):
        op.create_table(
            "rec_campaign_dispatches",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("dispatch_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("asset_id", sa.Integer(), sa.ForeignKey("rec_affected_assets.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("booking_fee_inr", sa.Float(), nullable=False),
            sa.Column("inspection_fee_inr", sa.Float(), nullable=False),
            sa.Column("remedy_notes", sa.String(length=180), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "rec_oem_reimbursements"):
        op.create_table(
            "rec_oem_reimbursements",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("claim_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("bulletin_id", sa.Integer(), sa.ForeignKey("rec_oem_bulletins.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("units_remedied", sa.Integer(), nullable=False),
            sa.Column("claim_amount_inr", sa.Float(), nullable=False),
            sa.Column("settled", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "rec_oem_reimbursements",
        "rec_campaign_dispatches",
        "rec_affected_assets",
        "rec_oem_bulletins",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
