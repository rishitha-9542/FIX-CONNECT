"""Add preventive maintenance AMC plans, subscriptions, visit schedules, and renewal event tables

Revision ID: 20261205_03
Revises: 20261205_02
Create Date: 2026-12-04 13:50:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_03"
down_revision = "20261205_02"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "amc_plans"):
        op.create_table(
            "amc_plans",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("plan_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("name", sa.String(length=120), nullable=False),
            sa.Column("tier", sa.String(length=24), nullable=False, index=True),
            sa.Column("device_category", sa.String(length=80), nullable=False, index=True),
            sa.Column("duration_months", sa.Integer(), nullable=False),
            sa.Column("included_visits", sa.Integer(), nullable=False),
            sa.Column("visit_frequency", sa.String(length=24), nullable=False),
            sa.Column("base_price", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("gst_rate_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("parts_discount_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("priority_sla_hours", sa.Integer(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true(), index=True),
            sa.Column("features_json", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "amc_subscriptions"):
        op.create_table(
            "amc_subscriptions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("contract_number", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column(
                "customer_id",
                sa.Integer(),
                sa.ForeignKey("customers.id", ondelete="RESTRICT"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "plan_id",
                sa.Integer(),
                sa.ForeignKey("amc_plans.id", ondelete="RESTRICT"),
                nullable=False,
                index=True,
            ),
            sa.Column("appliance_label", sa.String(length=120), nullable=False),
            sa.Column("appliance_serial", sa.String(length=60), nullable=False, index=True),
            sa.Column("service_address", sa.Text(), nullable=False),
            sa.Column("pincode", sa.String(length=10), nullable=False, index=True),
            sa.Column("start_date", sa.Date(), nullable=False, index=True),
            sa.Column("end_date", sa.Date(), nullable=False, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("auto_renew", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("visits_total", sa.Integer(), nullable=False),
            sa.Column("visits_remaining", sa.Integer(), nullable=False),
            sa.Column("total_paid", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("gst_paid", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("cancelled_at", sa.DateTime(), nullable=True),
            sa.Column("refund_amount", sa.Numeric(precision=12, scale=2), nullable=True),
            sa.Column("cancellation_reason", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "amc_visit_schedules"):
        op.create_table(
            "amc_visit_schedules",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "subscription_id",
                sa.Integer(),
                sa.ForeignKey("amc_subscriptions.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("visit_sequence", sa.Integer(), nullable=False),
            sa.Column("scheduled_date", sa.Date(), nullable=False, index=True),
            sa.Column("window_start_date", sa.Date(), nullable=False),
            sa.Column("window_end_date", sa.Date(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("linked_booking_id", sa.String(length=40), nullable=True),
            sa.Column("assigned_technician_id", sa.Integer(), nullable=True),
            sa.Column("inspection_notes", sa.Text(), nullable=True),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "amc_renewal_events"):
        op.create_table(
            "amc_renewal_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "subscription_id",
                sa.Integer(),
                sa.ForeignKey("amc_subscriptions.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("event_type", sa.String(length=30), nullable=False, index=True),
            sa.Column("previous_end_date", sa.Date(), nullable=True),
            sa.Column("new_end_date", sa.Date(), nullable=True),
            sa.Column("amount_delta", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column(
                "actor_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="RESTRICT"),
                nullable=False,
                index=True,
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for table_name in (
        "amc_renewal_events",
        "amc_visit_schedules",
        "amc_subscriptions",
        "amc_plans",
    ):
        if _table_exists(bind, table_name):
            op.drop_table(table_name)
