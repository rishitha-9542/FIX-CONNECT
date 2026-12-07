"""Add customer saved addresses, household delegates, and booking preference template tables

Revision ID: 20261205_20
Revises: 20261205_19
Create Date: 2026-12-04 17:12:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_20"
down_revision = "20261205_19"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "cp_saved_addresses"):
        op.create_table(
            "cp_saved_addresses",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("address_ref", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("label", sa.String(length=24), nullable=False, index=True),
            sa.Column("recipient_name", sa.String(length=120), nullable=False),
            sa.Column("contact_phone", sa.String(length=15), nullable=False),
            sa.Column("street_line", sa.String(length=255), nullable=False),
            sa.Column("landmark", sa.String(length=160), nullable=True),
            sa.Column("city", sa.String(length=100), nullable=False),
            sa.Column("pincode", sa.String(length=6), nullable=False, index=True),
            sa.Column("municipal_zone", sa.String(length=30), nullable=False, index=True),
            sa.Column("floor_and_lift_info", sa.String(length=160), nullable=True),
            sa.Column("is_default", sa.Boolean(), nullable=False, index=True),
            sa.Column("active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cp_household_delegates"):
        op.create_table(
            "cp_household_delegates",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("delegate_ref", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("full_name", sa.String(length=120), nullable=False),
            sa.Column("relationship", sa.String(length=20), nullable=False),
            sa.Column("phone", sa.String(length=15), nullable=False),
            sa.Column("can_approve_estimates", sa.Boolean(), nullable=False),
            sa.Column("max_approval_limit_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("emergency_contact", sa.Boolean(), nullable=False),
            sa.Column("verified_otp_flag", sa.Boolean(), nullable=False),
            sa.Column("active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cp_booking_templates"):
        op.create_table(
            "cp_booking_templates",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("template_ref", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("template_name", sa.String(length=120), nullable=False),
            sa.Column("appliance_category", sa.String(length=80), nullable=False, index=True),
            sa.Column("preferred_slot", sa.String(length=20), nullable=False),
            sa.Column(
                "address_id",
                sa.Integer(),
                sa.ForeignKey("cp_saved_addresses.id", ondelete="SET NULL"),
                nullable=True,
                index=True,
            ),
            sa.Column("preferred_language", sa.String(length=8), nullable=False),
            sa.Column("special_instructions", sa.Text(), nullable=True),
            sa.Column("call_before_arrival", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "cp_booking_templates",
        "cp_household_delegates",
        "cp_saved_addresses",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
