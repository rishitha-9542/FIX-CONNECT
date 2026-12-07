"""Add warranty claims hub reserve pools, defect clusters, revisit dispatches, and rework chargebacks tables

Revision ID: 20261207_30
Revises: 20261207_29
Create Date: 2026-12-07 05:25:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_30"
down_revision = "20261207_29"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "wc_reserve_pools"):
        op.create_table(
            "wc_reserve_pools",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("pool_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("period_month", sa.String(length=7), nullable=False, index=True),
            sa.Column("appliance_category", sa.String(length=32), nullable=False, index=True),
            sa.Column("opening_balance_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("total_topped_up_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("total_drawn_down_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("current_balance_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("committed_liability_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("minimum_solvency_floor_inr", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("solvency_status", sa.String(length=24), nullable=False, index=True),
            sa.Column("last_ledger_note", sa.Text(), nullable=True),
            sa.Column("managed_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("period_month", "appliance_category", name="uq_wc_pool_period_category"),
        )

    if not _table_exists(bind, "wc_defect_clusters"):
        op.create_table(
            "wc_defect_clusters",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("cluster_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("appliance_category", sa.String(length=32), nullable=False, index=True),
            sa.Column("normalized_symptom", sa.String(length=160), nullable=False, index=True),
            sa.Column("root_cause_label", sa.String(length=160), nullable=False),
            sa.Column("primary_fault_party", sa.String(length=32), nullable=False, index=True),
            sa.Column("oem_part_sku", sa.String(length=64), nullable=True, index=True),
            sa.Column("claim_count", sa.Integer(), nullable=False),
            sa.Column("affected_bookings_json", sa.Text(), nullable=False),
            sa.Column("affected_technicians_json", sa.Text(), nullable=False),
            sa.Column("avg_days_since_repair", sa.Float(), nullable=False),
            sa.Column("severity_tier", sa.String(length=24), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("escalation_notes", sa.Text(), nullable=True),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "wc_revisit_dispatches"):
        op.create_table(
            "wc_revisit_dispatches",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("dispatch_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("original_booking_id", sa.String(length=32), nullable=False, index=True),
            sa.Column("warranty_claim_id", sa.String(length=32), nullable=True, index=True),
            sa.Column("cluster_id", sa.Integer(), sa.ForeignKey("wc_defect_clusters.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("reserve_pool_id", sa.Integer(), sa.ForeignKey("wc_reserve_pools.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("original_technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("assigned_technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("appliance_category", sa.String(length=32), nullable=False, index=True),
            sa.Column("symptom", sa.String(length=255), nullable=False),
            sa.Column("repair_completed_at", sa.DateTime(), nullable=False),
            sa.Column("claim_filed_at", sa.DateTime(), nullable=False),
            sa.Column("days_since_repair", sa.Integer(), nullable=False),
            sa.Column("scheduled_date", sa.Date(), nullable=False, index=True),
            sa.Column("time_slot", sa.String(length=20), nullable=False),
            sa.Column("inspection_fee_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("labor_fee_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("estimated_revisit_cost_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("fault_party", sa.String(length=32), nullable=False),
            sa.Column("tech_liability_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("oem_liability_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("reserve_liability_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("customer_misuse_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("dispatch_status", sa.String(length=28), nullable=False, index=True),
            sa.Column("resolution_notes", sa.Text(), nullable=True),
            sa.Column("dispatched_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "wc_rework_chargebacks"):
        op.create_table(
            "wc_rework_chargebacks",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("chargeback_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("revisit_dispatch_id", sa.Integer(), sa.ForeignKey("wc_revisit_dispatches.id", ondelete="CASCADE"), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("reserve_pool_id", sa.Integer(), sa.ForeignKey("wc_reserve_pools.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("base_rework_cost_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("liability_ratio_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("chargeback_amount_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("status", sa.String(length=28), nullable=False, index=True),
            sa.Column("rationale", sa.Text(), nullable=False),
            sa.Column("appeal_reason", sa.Text(), nullable=True),
            sa.Column("appealed_at", sa.DateTime(), nullable=True),
            sa.Column("appeal_deadline_at", sa.DateTime(), nullable=False),
            sa.Column("adjudicated_amount_inr", sa.Numeric(precision=10, scale=2), nullable=True),
            sa.Column("adjudication_notes", sa.Text(), nullable=True),
            sa.Column("adjudicated_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("adjudicated_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "wc_rework_chargebacks",
        "wc_revisit_dispatches",
        "wc_defect_clusters",
        "wc_reserve_pools",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
