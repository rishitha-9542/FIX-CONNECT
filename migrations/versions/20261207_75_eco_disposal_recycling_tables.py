"""Add eco disposal and recycling tables

Revision ID: 20261207_75
Revises: 20261207_74
Create Date: 2026-12-07 18:52:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20261207_75"
down_revision = "20261207_74"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "eco_pickup_requests"):
        op.create_table(
            "eco_pickup_requests",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("pickup_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("appliance_category", sa.String(length=32), nullable=False),
            sa.Column("estimated_weight_kg", sa.Float(), nullable=False),
            sa.Column("pickup_status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "eco_recycler_manifests"):
        op.create_table(
            "eco_recycler_manifests",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("manifest_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("pickup_id", sa.Integer(), sa.ForeignKey("eco_pickup_requests.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("recycler_code", sa.String(length=40), nullable=False),
            sa.Column("actual_weight_kg", sa.Float(), nullable=False),
            sa.Column("certificate_url", sa.String(length=200), nullable=False),
            sa.Column("dispatched_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "eco_green_credits"):
        op.create_table(
            "eco_green_credits",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("credit_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("pickup_id", sa.Integer(), sa.ForeignKey("eco_pickup_requests.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("credits_inr", sa.Float(), nullable=False),
            sa.Column("redeemed", sa.Boolean(), nullable=False),
            sa.Column("issued_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "eco_compliance_certs"):
        op.create_table(
            "eco_compliance_certs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("cert_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("manifest_id", sa.Integer(), sa.ForeignKey("eco_recycler_manifests.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("cpcb_form_code", sa.String(length=32), nullable=False),
            sa.Column("verified", sa.Boolean(), nullable=False),
            sa.Column("issued_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "eco_compliance_certs",
        "eco_green_credits",
        "eco_recycler_manifests",
        "eco_pickup_requests",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
