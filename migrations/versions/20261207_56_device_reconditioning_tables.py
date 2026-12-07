"""Add device reconditioning intake units, work orders, QC certificates & resale listings

Revision ID: 20261207_56
Revises: 20261207_55
Create Date: 2026-12-07 16:04:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_56"
down_revision = "20261207_55"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "drc_intake_units"):
        op.create_table(
            "drc_intake_units",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("unit_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("device_category", sa.String(length=48), nullable=False, index=True),
            sa.Column("brand_model", sa.String(length=100), nullable=False),
            sa.Column("serial_number", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("acquisition_cost_inr", sa.Float(), nullable=False),
            sa.Column("stage", sa.String(length=24), nullable=False, index=True),
            sa.Column("grade", sa.String(length=16), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "drc_work_orders"):
        op.create_table(
            "drc_work_orders",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("order_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("unit_id", sa.Integer(), sa.ForeignKey("drc_intake_units.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("parts_cost_inr", sa.Float(), nullable=False),
            sa.Column("labor_cost_inr", sa.Float(), nullable=False),
            sa.Column("completed", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "drc_qc_certificates"):
        op.create_table(
            "drc_qc_certificates",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("cert_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("unit_id", sa.Integer(), sa.ForeignKey("drc_intake_units.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("electrical_safety_ok", sa.Boolean(), nullable=False),
            sa.Column("cosmetic_score", sa.Integer(), nullable=False),
            sa.Column("assigned_grade", sa.String(length=16), nullable=False),
            sa.Column("warranty_months", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "drc_resale_listings"):
        op.create_table(
            "drc_resale_listings",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("listing_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("unit_id", sa.Integer(), sa.ForeignKey("drc_intake_units.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("suggested_price_inr", sa.Float(), nullable=False),
            sa.Column("margin_pct", sa.Float(), nullable=False),
            sa.Column("is_published", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "drc_resale_listings",
        "drc_qc_certificates",
        "drc_work_orders",
        "drc_intake_units",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
