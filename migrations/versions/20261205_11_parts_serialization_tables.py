"""Add serialized part units, van trunk allocations, custody events, and quarantine hold tables

Revision ID: 20261205_11
Revises: 20261205_10
Create Date: 2026-12-04 15:10:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_11"
down_revision = "20261205_10"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "parts_serialized_units"):
        op.create_table(
            "parts_serialized_units",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("serial_number", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("composite_barcode_text", sa.String(length=140), nullable=False, unique=True),
            sa.Column("gtin_14", sa.String(length=20), nullable=False, index=True),
            sa.Column("code128_checksum", sa.Integer(), nullable=False),
            sa.Column("sku", sa.String(length=60), nullable=False, index=True),
            sa.Column("part_name", sa.String(length=160), nullable=False),
            sa.Column("batch_number", sa.String(length=60), nullable=False, index=True),
            sa.Column("warehouse_code", sa.String(length=32), nullable=False, index=True),
            sa.Column("custody_holder_type", sa.String(length=30), nullable=False, index=True),
            sa.Column("assigned_technician_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("installed_booking_id", sa.String(length=40), nullable=True, index=True),
            sa.Column("warranty_expiry_date", sa.Date(), nullable=True),
            sa.Column("unit_cost", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "parts_van_trunk_allocations"):
        op.create_table(
            "parts_van_trunk_allocations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("allocation_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("van_code", sa.String(length=32), nullable=False),
            sa.Column(
                "serialized_unit_id",
                sa.Integer(),
                sa.ForeignKey("parts_serialized_units.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("max_hold_days", sa.Integer(), nullable=False),
            sa.Column("issued_at", sa.DateTime(), nullable=False),
            sa.Column("due_return_at", sa.Date(), nullable=False),
            sa.Column("returned_or_consumed_at", sa.DateTime(), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "parts_custody_events"):
        op.create_table(
            "parts_custody_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("event_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "serialized_unit_id",
                sa.Integer(),
                sa.ForeignKey("parts_serialized_units.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("event_type", sa.String(length=30), nullable=False, index=True),
            sa.Column("from_location", sa.String(length=64), nullable=False),
            sa.Column("to_location", sa.String(length=64), nullable=False),
            sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("booking_id", sa.String(length=40), nullable=True, index=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("recorded_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "parts_quarantine_holds"):
        op.create_table(
            "parts_quarantine_holds",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("quarantine_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "serialized_unit_id",
                sa.Integer(),
                sa.ForeignKey("parts_serialized_units.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("defect_category", sa.String(length=30), nullable=False, index=True),
            sa.Column("batch_recall_flag", sa.Boolean(), nullable=False),
            sa.Column("disposition", sa.String(length=24), nullable=False, index=True),
            sa.Column("severity", sa.String(length=16), nullable=False),
            sa.Column("reason_notes", sa.Text(), nullable=True),
            sa.Column("quarantined_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("resolved_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("quarantined_at", sa.DateTime(), nullable=False),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
        )


def downgrade() -> None:
    for tbl in (
        "parts_quarantine_holds",
        "parts_custody_events",
        "parts_van_trunk_allocations",
        "parts_serialized_units",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
