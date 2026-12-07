"""Add multi-branch hub, staff allocation, bay capacity, royalty, and escalation tables

Revision ID: 20261205_02
Revises: 20261205_01
Create Date: 2026-12-04 13:40:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_02"
down_revision = "20261205_01"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "service_branches"):
        op.create_table(
            "service_branches",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("branch_code", sa.String(length=32), nullable=False, unique=True, index=True),
            sa.Column("name", sa.String(length=140), nullable=False),
            sa.Column("branch_type", sa.String(length=30), nullable=False, index=True),
            sa.Column("city", sa.String(length=100), nullable=False, index=True),
            sa.Column("state_code", sa.String(length=4), nullable=False, index=True),
            sa.Column("pincode", sa.String(length=6), nullable=False, index=True),
            sa.Column("latitude", sa.Numeric(precision=10, scale=7), nullable=False),
            sa.Column("longitude", sa.Numeric(precision=10, scale=7), nullable=False),
            sa.Column("gstin", sa.String(length=15), nullable=False),
            sa.Column("service_radius_km", sa.Numeric(precision=6, scale=2), nullable=False),
            sa.Column("daily_bay_capacity", sa.Integer(), nullable=False),
            sa.Column("operating_hours_json", sa.Text(), nullable=False),
            sa.Column(
                "manager_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
                index=True,
            ),
            sa.Column("status", sa.String(length=30), nullable=False, index=True),
            sa.Column("royalty_rate_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("marketing_fund_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("tds_rate_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "branch_staff_assignments"):
        op.create_table(
            "branch_staff_assignments",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "branch_id",
                sa.Integer(),
                sa.ForeignKey("service_branches.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "technician_id",
                sa.Integer(),
                sa.ForeignKey("technicians.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("role_title", sa.String(length=30), nullable=False),
            sa.Column("allocation_pct", sa.Integer(), nullable=False),
            sa.Column("shift_window", sa.String(length=20), nullable=False),
            sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("effective_from", sa.Date(), nullable=False),
            sa.Column("effective_to", sa.Date(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "branch_capacity_windows"):
        op.create_table(
            "branch_capacity_windows",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "branch_id",
                sa.Integer(),
                sa.ForeignKey("service_branches.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("window_date", sa.String(length=10), nullable=False, index=True),
            sa.Column("slot_name", sa.String(length=20), nullable=False),
            sa.Column("total_bays", sa.Integer(), nullable=False),
            sa.Column("reserved_bays", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("blocked_bays", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("hold_reason", sa.String(length=255), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("branch_id", "window_date", "slot_name", name="uq_branch_window_slot"),
        )

    if not _table_exists(bind, "branch_royalty_settlements"):
        op.create_table(
            "branch_royalty_settlements",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("settlement_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "branch_id",
                sa.Integer(),
                sa.ForeignKey("service_branches.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("period_month", sa.String(length=7), nullable=False, index=True),
            sa.Column("gross_revenue", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("parts_passthrough", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("commissionable_revenue", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("royalty_fee", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("marketing_fee", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("gst_on_fees", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("tds_withheld", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("net_franchise_remittance", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("utr_reference", sa.String(length=64), nullable=True),
            sa.Column("settled_at", sa.DateTime(), nullable=True),
            sa.Column(
                "created_by_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
                index=True,
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "branch_escalation_transfers"):
        op.create_table(
            "branch_escalation_transfers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("booking_id", sa.String(length=40), nullable=False, index=True),
            sa.Column(
                "from_branch_id",
                sa.Integer(),
                sa.ForeignKey("service_branches.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "to_branch_id",
                sa.Integer(),
                sa.ForeignKey("service_branches.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("priority", sa.String(length=20), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column(
                "decided_by_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
                index=True,
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for table_name in (
        "branch_escalation_transfers",
        "branch_royalty_settlements",
        "branch_capacity_windows",
        "branch_staff_assignments",
        "service_branches",
    ):
        if _table_exists(bind, table_name):
            op.drop_table(table_name)
