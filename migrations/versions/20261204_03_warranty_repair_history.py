"""Add warranty certificates and warranty claim lifecycle event tables

Revision ID: 20261204_03
Revises: 20261204_02
Create Date: 2026-12-04 07:45:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261204_03"
down_revision = "20261204_02"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "warranty_certificates"):
        op.create_table(
            "warranty_certificates",
            sa.Column("id", sa.String(length=32), primary_key=True),
            sa.Column("booking_id", sa.String(length=20), nullable=False, unique=True, index=True),
            sa.Column("repair_record_id", sa.Integer(), nullable=True, index=True),
            sa.Column("customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=True, index=True),
            sa.Column("device_category", sa.String(length=100), nullable=False),
            sa.Column("work_summary", sa.Text(), nullable=False),
            sa.Column("parts_covered", sa.Text(), nullable=False),
            sa.Column("coverage_days", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("claim_count", sa.Integer(), nullable=False),
            sa.Column("certificate_hash", sa.String(length=64), nullable=False),
            sa.Column("issued_at", sa.DateTime(), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "warranty_claim_events"):
        op.create_table(
            "warranty_claim_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("claim_id", sa.String(length=32), nullable=False, index=True),
            sa.Column("event_type", sa.String(length=40), nullable=False),
            sa.Column("notes", sa.Text(), nullable=False),
            sa.Column("actor_user_id", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    if _table_exists(bind, "warranty_claim_events"):
        op.drop_table("warranty_claim_events")
    if _table_exists(bind, "warranty_certificates"):
        op.drop_table("warranty_certificates")
