"""Add procurement RFQ requisitions, vendor bids, bid awards, and rate contracts tables

Revision ID: 20261205_12
Revises: 20261205_11
Create Date: 2026-12-04 15:48:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_12"
down_revision = "20261205_11"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "proc_rfq_requisitions"):
        op.create_table(
            "proc_rfq_requisitions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rfq_number", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("title", sa.String(length=160), nullable=False),
            sa.Column("sku", sa.String(length=60), nullable=False, index=True),
            sa.Column("part_description", sa.String(length=180), nullable=False),
            sa.Column("quantity_requested", sa.Integer(), nullable=False),
            sa.Column("target_unit_price", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("delivery_hub_code", sa.String(length=32), nullable=False),
            sa.Column("bidding_deadline", sa.Date(), nullable=False),
            sa.Column("price_weight_pct", sa.Integer(), nullable=False),
            sa.Column("lead_time_weight_pct", sa.Integer(), nullable=False),
            sa.Column("quality_weight_pct", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "proc_vendor_bids"):
        op.create_table(
            "proc_vendor_bids",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("bid_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "rfq_id",
                sa.Integer(),
                sa.ForeignKey("proc_rfq_requisitions.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("vendor_name", sa.String(length=120), nullable=False, index=True),
            sa.Column("vendor_gstin", sa.String(length=15), nullable=True),
            sa.Column("quoted_unit_price", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("gst_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("landed_total", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("lead_time_days", sa.Integer(), nullable=False),
            sa.Column("warranty_months", sa.Integer(), nullable=False),
            sa.Column("oem_tier", sa.String(length=30), nullable=False),
            sa.Column("weighted_score", sa.Float(), nullable=False),
            sa.Column("bid_status", sa.String(length=20), nullable=False, index=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("submitted_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "proc_bid_awards"):
        op.create_table(
            "proc_bid_awards",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("award_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "rfq_id",
                sa.Integer(),
                sa.ForeignKey("proc_rfq_requisitions.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "winning_bid_id",
                sa.Integer(),
                sa.ForeignKey("proc_vendor_bids.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("vendor_name", sa.String(length=120), nullable=False),
            sa.Column("awarded_quantity", sa.Integer(), nullable=False),
            sa.Column("awarded_unit_price", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("total_award_value", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("lock_rate_contract", sa.Boolean(), nullable=False),
            sa.Column("justification", sa.Text(), nullable=True),
            sa.Column("awarded_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("awarded_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "proc_rate_contracts"):
        op.create_table(
            "proc_rate_contracts",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("contract_number", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("vendor_name", sa.String(length=120), nullable=False, index=True),
            sa.Column("vendor_gstin", sa.String(length=15), nullable=True),
            sa.Column("sku", sa.String(length=60), nullable=False, index=True),
            sa.Column("locked_unit_price", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("min_order_qty", sa.Integer(), nullable=False),
            sa.Column("max_order_qty", sa.Integer(), nullable=False),
            sa.Column("valid_from", sa.Date(), nullable=False),
            sa.Column("valid_to", sa.Date(), nullable=False),
            sa.Column(
                "source_award_id",
                sa.Integer(),
                sa.ForeignKey("proc_bid_awards.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "proc_rate_contracts",
        "proc_bid_awards",
        "proc_vendor_bids",
        "proc_rfq_requisitions",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
