"""Add auth security, escrow, tax withholding, comms, inventory, scheduling, and dispatch tables

Revision ID: 20261204_05
Revises: 20261204_04
Create Date: 2026-12-04 12:50:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261204_05"
down_revision = "20261204_04"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "password_reset_tokens"):
        op.create_table(
            "password_reset_tokens",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("token_hash", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("used_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "revoked_tokens"):
        op.create_table(
            "revoked_tokens",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("jti", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("user_id", sa.Integer(), nullable=True, index=True),
            sa.Column("expires_at", sa.DateTime(), nullable=True),
            sa.Column("revoked_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "escrow_vaults"):
        op.create_table(
            "escrow_vaults",
            sa.Column("booking_id", sa.String(length=40), primary_key=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("gross_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("taxable_base", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("gst_collected", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("platform_commission", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("technician_gross", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("tds_194c_withheld", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("technician_net_payable", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("payment_method", sa.String(length=50), nullable=False),
            sa.Column("escrow_status", sa.String(length=40), nullable=False, index=True),
            sa.Column("handshake_otp_hash", sa.String(length=64), nullable=False),
            sa.Column("dispute_hold", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("dispute_reason", sa.Text(), nullable=True),
            sa.Column("refund_reason", sa.Text(), nullable=True),
            sa.Column("settlement_tx_id", sa.String(length=64), nullable=True),
            sa.Column("deposit_timestamp", sa.String(length=64), nullable=False),
            sa.Column("released_timestamp", sa.String(length=64), nullable=True),
            sa.Column("refunded_at", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "escrow_ledger_entries"):
        op.create_table(
            "escrow_ledger_entries",
            sa.Column("entry_id", sa.String(length=40), primary_key=True),
            sa.Column("reference_id", sa.String(length=80), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("total_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("debits_json", sa.Text(), nullable=False),
            sa.Column("credits_json", sa.Text(), nullable=False),
            sa.Column("timestamp", sa.String(length=64), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "contractor_tax_profiles"):
        op.create_table(
            "contractor_tax_profiles",
            sa.Column("technician_id", sa.Integer(), primary_key=True),
            sa.Column("full_name", sa.String(length=150), nullable=False),
            sa.Column("pan_number", sa.String(length=20), nullable=False),
            sa.Column("entity_type", sa.String(length=30), nullable=False),
            sa.Column("is_pan_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("is_itr_filed_last_year", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("fy_cumulative_payout", sa.Numeric(precision=14, scale=2), nullable=False),
            sa.Column("fy_cumulative_tds", sa.Numeric(precision=14, scale=2), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "tds_withholding_entries"):
        op.create_table(
            "tds_withholding_entries",
            sa.Column("deduction_id", sa.String(length=40), primary_key=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("booking_id", sa.String(length=40), nullable=False, index=True),
            sa.Column("gross_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("applicable_tds_rate_pct", sa.Numeric(precision=6, scale=2), nullable=False),
            sa.Column("tds_amount_deducted", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("net_payout_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("tds_section", sa.String(length=40), nullable=False),
            sa.Column("challan_period_quarter", sa.String(length=30), nullable=False, index=True),
            sa.Column("assessment_year", sa.String(length=20), nullable=False),
            sa.Column("challan_deposited", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("challan_bsr_code", sa.String(length=20), nullable=True),
            sa.Column("challan_serial_no", sa.String(length=40), nullable=True),
            sa.Column("deducted_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "notification_preferences"):
        op.create_table(
            "notification_preferences",
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                primary_key=True,
            ),
            sa.Column("preferred_language", sa.String(length=10), nullable=False),
            sa.Column("in_app_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("sms_sim_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("whatsapp_sim_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("quiet_hours_start", sa.String(length=10), nullable=True),
            sa.Column("quiet_hours_end", sa.String(length=10), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "communication_dispatch_logs"):
        op.create_table(
            "communication_dispatch_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("booking_id", sa.String(length=40), nullable=True, index=True),
            sa.Column("event_code", sa.String(length=50), nullable=False, index=True),
            sa.Column("channel", sa.String(length=30), nullable=False),
            sa.Column("language", sa.String(length=10), nullable=False),
            sa.Column("rendered_message", sa.Text(), nullable=False),
            sa.Column("status", sa.String(length=30), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "purchase_orders"):
        op.create_table(
            "purchase_orders",
            sa.Column("po_number", sa.String(length=60), primary_key=True),
            sa.Column("distributor_id", sa.String(length=40), nullable=False, index=True),
            sa.Column("distributor_name", sa.String(length=150), nullable=False),
            sa.Column("destination_hub", sa.String(length=200), nullable=False),
            sa.Column("status", sa.String(length=40), nullable=False, index=True),
            sa.Column("items_json", sa.Text(), nullable=False),
            sa.Column("subtotal", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("gst_amount", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("grand_total", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("audit_trail_json", sa.Text(), nullable=False),
            sa.Column(
                "created_by_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "warehouse_transfer_manifests"):
        op.create_table(
            "warehouse_transfer_manifests",
            sa.Column("manifest_id", sa.String(length=60), primary_key=True),
            sa.Column("source_warehouse_id", sa.String(length=40), nullable=False, index=True),
            sa.Column("source_warehouse_name", sa.String(length=150), nullable=False),
            sa.Column("target_warehouse_id", sa.String(length=40), nullable=False, index=True),
            sa.Column("target_warehouse_name", sa.String(length=150), nullable=False),
            sa.Column("status", sa.String(length=40), nullable=False, index=True),
            sa.Column("carrier", sa.String(length=150), nullable=False),
            sa.Column("items_json", sa.Text(), nullable=False),
            sa.Column("total_quantity", sa.Integer(), nullable=False),
            sa.Column("total_value_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("transit_losses_json", sa.Text(), nullable=False),
            sa.Column("dispatched_at", sa.String(length=64), nullable=True),
            sa.Column("received_at", sa.String(length=64), nullable=True),
            sa.Column(
                "created_by_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "spare_parts"):
        op.create_table(
            "spare_parts",
            sa.Column("part_id", sa.String(length=40), primary_key=True),
            sa.Column("name", sa.String(length=180), nullable=False),
            sa.Column("category", sa.String(length=80), nullable=False, index=True),
            sa.Column("sku", sa.String(length=80), nullable=False, unique=True, index=True),
            sa.Column("base_price", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("gst_percent", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("warranty_days", sa.Integer(), nullable=False),
            sa.Column("stock_quantity", sa.Integer(), nullable=False),
            sa.Column("reorder_threshold", sa.Integer(), nullable=False),
            sa.Column("compatible_brands_json", sa.Text(), nullable=False),
            sa.Column("compatible_models_json", sa.Text(), nullable=False),
            sa.Column("is_oem_certified", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "part_reservations"):
        op.create_table(
            "part_reservations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("booking_id", sa.String(length=40), nullable=False, index=True),
            sa.Column(
                "part_id",
                sa.String(length=40),
                sa.ForeignKey("spare_parts.part_id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("part_name", sa.String(length=180), nullable=False),
            sa.Column("quantity", sa.Integer(), nullable=False),
            sa.Column("unit_price", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("status", sa.String(length=30), nullable=False, index=True),
            sa.Column(
                "reserved_by_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "inventory_adjustment_logs"):
        op.create_table(
            "inventory_adjustment_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "part_id",
                sa.String(length=40),
                sa.ForeignKey("spare_parts.part_id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("delta_quantity", sa.Integer(), nullable=False),
            sa.Column("previous_quantity", sa.Integer(), nullable=False),
            sa.Column("new_quantity", sa.Integer(), nullable=False),
            sa.Column("reason", sa.String(length=255), nullable=False),
            sa.Column(
                "actor_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "slot_reservations"):
        op.create_table(
            "slot_reservations",
            sa.Column("slot_key", sa.String(length=80), primary_key=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("slot_date", sa.String(length=20), nullable=False, index=True),
            sa.Column("slot_id", sa.String(length=30), nullable=False),
            sa.Column("time_slot", sa.String(length=60), nullable=False),
            sa.Column("booking_id", sa.String(length=40), nullable=True, index=True),
            sa.Column("locality", sa.String(length=100), nullable=True),
            sa.Column("is_booked", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "technician_shift_logs"):
        op.create_table(
            "technician_shift_logs",
            sa.Column(
                "technician_id",
                sa.Integer(),
                sa.ForeignKey("technicians.id", ondelete="CASCADE"),
                primary_key=True,
            ),
            sa.Column("availability", sa.String(length=20), nullable=False, index=True),
            sa.Column("vehicle_info", sa.String(length=120), nullable=False),
            sa.Column("current_lat", sa.Float(), nullable=False),
            sa.Column("current_lon", sa.Float(), nullable=False),
            sa.Column("odometer_km_today", sa.Float(), nullable=False),
            sa.Column("shift_note", sa.String(length=255), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "dispatch_assignment_logs"):
        op.create_table(
            "dispatch_assignment_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("booking_id", sa.String(length=40), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("composite_priority_score", sa.Float(), nullable=False),
            sa.Column("fatigue_score", sa.Float(), nullable=False),
            sa.Column("transit_minutes", sa.Float(), nullable=False),
            sa.Column(
                "assigned_by_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("notes", sa.String(length=255), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for table_name in (
        "dispatch_assignment_logs",
        "technician_shift_logs",
        "slot_reservations",
        "inventory_adjustment_logs",
        "part_reservations",
        "spare_parts",
        "warehouse_transfer_manifests",
        "purchase_orders",
        "communication_dispatch_logs",
        "notification_preferences",
        "tds_withholding_entries",
        "contractor_tax_profiles",
        "escrow_ledger_entries",
        "escrow_vaults",
        "revoked_tokens",
        "password_reset_tokens",
    ):
        if _table_exists(bind, table_name):
            op.drop_table(table_name)
