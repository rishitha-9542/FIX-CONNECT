"""Add OEM part authenticity seals, manufacturer recall campaigns, refrigerant logs & recall claims tables

Revision ID: 20261207_34
Revises: 20261207_33
Create Date: 2026-12-07 11:55:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_34"
down_revision = "20261207_33"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "pw_authenticity_seals"):
        op.create_table(
            "pw_authenticity_seals",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("seal_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("part_sku", sa.String(length=64), nullable=False, index=True),
            sa.Column("manufacturer", sa.String(length=80), nullable=False),
            sa.Column("batch_code", sa.String(length=40), nullable=False, index=True),
            sa.Column("serial_number", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("hmac_signature", sa.String(length=64), nullable=False),
            sa.Column("oem_warranty_months", sa.Integer(), nullable=False),
            sa.Column("verification_count", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "pw_recall_campaigns"):
        op.create_table(
            "pw_recall_campaigns",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("campaign_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("manufacturer", sa.String(length=80), nullable=False),
            sa.Column("part_sku", sa.String(length=64), nullable=False, index=True),
            sa.Column("batch_code", sa.String(length=40), nullable=False, index=True),
            sa.Column("defect_reason", sa.Text(), nullable=False),
            sa.Column("safety_severity", sa.String(length=20), nullable=False),
            sa.Column("affected_units_flagged", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "pw_refrigerant_logs"):
        op.create_table(
            "pw_refrigerant_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("log_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("booking_id", sa.String(length=32), nullable=False, index=True),
            sa.Column("cylinder_serial", sa.String(length=48), nullable=False),
            sa.Column("refrigerant_type", sa.String(length=16), nullable=False),
            sa.Column("weight_issued_grams", sa.Float(), nullable=False),
            sa.Column("weight_charged_grams", sa.Float(), nullable=False),
            sa.Column("weight_recovered_grams", sa.Float(), nullable=False),
            sa.Column("unaccounted_loss_grams", sa.Float(), nullable=False),
            sa.Column("compliance_status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "pw_recall_claims"):
        op.create_table(
            "pw_recall_claims",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("claim_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("pw_recall_campaigns.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("seal_id", sa.Integer(), sa.ForeignKey("pw_authenticity_seals.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("replacement_cost_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("labor_allowance_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("total_recovery_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in ("pw_recall_claims", "pw_refrigerant_logs", "pw_recall_campaigns", "pw_authenticity_seals"):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
