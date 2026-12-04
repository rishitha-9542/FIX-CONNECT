"""Add complaint SLA escalation logs and compensation voucher tables

Revision ID: 20261204_02
Revises: 20261203_01
Create Date: 2026-12-04 07:35:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261204_02"
down_revision = "20261203_01"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "complaint_escalation_logs"):
        op.create_table(
            "complaint_escalation_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "complaint_id",
                sa.String(length=20),
                sa.ForeignKey("complaints.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("from_level", sa.String(length=40), nullable=False),
            sa.Column("to_level", sa.String(length=40), nullable=False),
            sa.Column("severity", sa.String(length=20), nullable=False),
            sa.Column("sla_breached", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column(
                "triggered_by_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "complaint_compensation_vouchers"):
        op.create_table(
            "complaint_compensation_vouchers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("voucher_code", sa.String(length=32), nullable=False, unique=True, index=True),
            sa.Column(
                "complaint_id",
                sa.String(length=20),
                sa.ForeignKey("complaints.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "customer_id",
                sa.Integer(),
                sa.ForeignKey("customers.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("tier", sa.String(length=64), nullable=False),
            sa.Column("voucher_amount", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("refund_percentage", sa.Integer(), nullable=False),
            sa.Column("fee_waiver", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column(
                "issued_by_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("issued_at", sa.DateTime(), nullable=False),
            sa.Column("redeemed_at", sa.DateTime(), nullable=True),
        )


def downgrade() -> None:
    bind = op.get_bind()
    if _table_exists(bind, "complaint_compensation_vouchers"):
        op.drop_table("complaint_compensation_vouchers")
    if _table_exists(bind, "complaint_escalation_logs"):
        op.drop_table("complaint_escalation_logs")
