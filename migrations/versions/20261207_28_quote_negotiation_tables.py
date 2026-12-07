"""Add multi-option quote negotiation & revision ledger tables

Revision ID: 20261207_28
Revises: 20261207_27
Create Date: 2026-12-07 05:20:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_28"
down_revision = "20261207_27"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "qn_package_bundles"):
        op.create_table(
            "qn_package_bundles",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("bundle_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.String(length=20), sa.ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("technicians.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("appliance_category", sa.String(length=80), nullable=False),
            sa.Column("diagnosis_summary", sa.Text(), nullable=False),
            sa.Column("parts_count", sa.Integer(), nullable=False),
            sa.Column("booking_fee_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("inspection_fee_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("gst_rate_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, index=True),
            sa.Column("locked_tier_id", sa.Integer(), nullable=True, index=True),
            sa.Column("locked_total_inr", sa.Numeric(precision=12, scale=2), nullable=True),
            sa.Column("locked_gst_inr", sa.Numeric(precision=12, scale=2), nullable=True),
            sa.Column("final_payable_inr", sa.Numeric(precision=12, scale=2), nullable=True),
            sa.Column("active_revision_no", sa.Integer(), nullable=False),
            sa.Column("max_negotiation_rounds", sa.Integer(), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=False, index=True),
            sa.Column("locked_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "qn_option_tiers"):
        op.create_table(
            "qn_option_tiers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("tier_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("bundle_id", sa.Integer(), sa.ForeignKey("qn_package_bundles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("tier_code", sa.String(length=32), nullable=False, index=True),
            sa.Column("tier_label", sa.String(length=80), nullable=False),
            sa.Column("parts_description", sa.Text(), nullable=False),
            sa.Column("parts_count", sa.Integer(), nullable=False),
            sa.Column("warranty_days", sa.Integer(), nullable=False),
            sa.Column("estimated_turnaround_hours", sa.Integer(), nullable=False),
            sa.Column("base_parts_cost_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("bundle_discount_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("bundle_discount_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("net_parts_cost_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("labor_cost_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("counter_discount_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("taxable_subtotal_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("gst_rate_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("gst_amount_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("gross_repair_total_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("inspection_offset_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("net_payable_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("wholesale_cogs_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("margin_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("margin_pct", sa.Float(), nullable=False),
            sa.Column("is_recommended", sa.Boolean(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("bundle_id", "tier_code", name="uq_qn_bundle_tier_code"),
        )

    if not _table_exists(bind, "qn_counter_offers"):
        op.create_table(
            "qn_counter_offers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("offer_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("bundle_id", sa.Integer(), sa.ForeignKey("qn_package_bundles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("tier_id", sa.Integer(), sa.ForeignKey("qn_option_tiers.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("round_number", sa.Integer(), nullable=False),
            sa.Column("initiated_by_role", sa.String(length=20), nullable=False),
            sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("original_subtotal_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("proposed_subtotal_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("requested_discount_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("proposed_gst_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("proposed_gross_total_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("proposed_net_payable_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("projected_margin_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("projected_margin_pct", sa.Float(), nullable=False),
            sa.Column("feasibility_grade", sa.String(length=32), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("customer_note", sa.Text(), nullable=True),
            sa.Column("technician_response_note", sa.Text(), nullable=True),
            sa.Column("responded_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("responded_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "qn_lock_revisions"):
        op.create_table(
            "qn_lock_revisions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("revision_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("bundle_id", sa.Integer(), sa.ForeignKey("qn_package_bundles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("tier_id", sa.Integer(), sa.ForeignKey("qn_option_tiers.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("revision_no", sa.Integer(), nullable=False),
            sa.Column("event_type", sa.String(length=40), nullable=False, index=True),
            sa.Column("actor_role", sa.String(length=20), nullable=False),
            sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("selected_tier_code", sa.String(length=32), nullable=True),
            sa.Column("taxable_subtotal_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("gst_amount_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("inspection_fee_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("inspection_offset_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("final_payable_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("margin_leakage_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("lock_hash", sa.String(length=64), nullable=False, index=True),
            sa.Column("snapshot_json", sa.Text(), nullable=False),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("bundle_id", "revision_no", name="uq_qn_bundle_revision_no"),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "qn_lock_revisions",
        "qn_counter_offers",
        "qn_option_tiers",
        "qn_package_bundles",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
