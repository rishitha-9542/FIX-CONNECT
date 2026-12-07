"""Add customer appliance passports, service events, ownership transfers, and e-waste trade-in quotes

Revision ID: 20261205_06
Revises: 20261205_05
Create Date: 2026-12-04 14:22:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_06"
down_revision = "20261205_05"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "customer_appliances"):
        op.create_table(
            "customer_appliances",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("passport_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("nickname", sa.String(length=120), nullable=False),
            sa.Column("device_category", sa.String(length=80), nullable=False, index=True),
            sa.Column("brand", sa.String(length=80), nullable=False),
            sa.Column("model_number", sa.String(length=100), nullable=False),
            sa.Column("serial_number", sa.String(length=80), nullable=False, unique=True, index=True),
            sa.Column("purchase_date", sa.Date(), nullable=False),
            sa.Column("purchase_price", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("warranty_months", sa.Integer(), nullable=False),
            sa.Column("energy_star_rating", sa.Integer(), nullable=False),
            sa.Column("health_score", sa.Integer(), nullable=False),
            sa.Column("cumulative_repair_spend", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("service_count", sa.Integer(), nullable=False),
            sa.Column("last_serviced_on", sa.Date(), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("pincode", sa.String(length=6), nullable=True, index=True),
            sa.Column("water_tds_ppm", sa.Integer(), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "appliance_service_events"):
        op.create_table(
            "appliance_service_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("appliance_id", sa.Integer(), sa.ForeignKey("customer_appliances.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("booking_id", sa.String(length=40), nullable=True, index=True),
            sa.Column("event_type", sa.String(length=30), nullable=False, index=True),
            sa.Column("event_date", sa.Date(), nullable=False, index=True),
            sa.Column("repair_cost", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("health_score_after", sa.Integer(), nullable=False),
            sa.Column("technician_notes", sa.Text(), nullable=True),
            sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "appliance_ownership_transfers"):
        op.create_table(
            "appliance_ownership_transfers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("transfer_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("appliance_id", sa.Integer(), sa.ForeignKey("customer_appliances.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("from_customer_id", sa.Integer(), sa.ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("to_customer_id", sa.Integer(), sa.ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("resale_verified", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("transferred_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "ewaste_trade_in_quotes"):
        op.create_table(
            "ewaste_trade_in_quotes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("quote_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("appliance_id", sa.Integer(), sa.ForeignKey("customer_appliances.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("age_years", sa.Numeric(precision=4, scale=1), nullable=False),
            sa.Column("repair_to_value_ratio", sa.Numeric(precision=6, scale=4), nullable=False),
            sa.Column("ber_triggered", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("trade_in_value", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("ewaste_recycling_bonus", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("total_credit", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("certificate_hash", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for table_name in (
        "ewaste_trade_in_quotes",
        "appliance_ownership_transfers",
        "appliance_service_events",
        "customer_appliances",
    ):
        if _table_exists(bind, table_name):
            op.drop_table(table_name)
