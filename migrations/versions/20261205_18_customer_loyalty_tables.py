"""Add customer loyalty wallet, coin transactions, referrals, and vouchers tables

Revision ID: 20261205_18
Revises: 20261205_17
Create Date: 2026-12-04 16:56:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_18"
down_revision = "20261205_17"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "loy_wallets"):
        op.create_table(
            "loy_wallets",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "customer_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                unique=True,
                index=True,
            ),
            sa.Column("coin_balance", sa.Integer(), nullable=False),
            sa.Column("lifetime_earned_coins", sa.Integer(), nullable=False),
            sa.Column("tier", sa.String(length=20), nullable=False, index=True),
            sa.Column("referral_code", sa.String(length=24), nullable=False, unique=True, index=True),
            sa.Column("birth_month", sa.Integer(), nullable=True),
            sa.Column("active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "loy_coin_transactions"):
        op.create_table(
            "loy_coin_transactions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("txn_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "wallet_id",
                sa.Integer(),
                sa.ForeignKey("loy_wallets.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("txn_type", sa.String(length=30), nullable=False, index=True),
            sa.Column("delta_coins", sa.Integer(), nullable=False),
            sa.Column("balance_after", sa.Integer(), nullable=False),
            sa.Column("reference_booking_id", sa.String(length=40), nullable=True, index=True),
            sa.Column("description", sa.String(length=255), nullable=True),
            sa.Column("expires_on", sa.Date(), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "loy_referrals"):
        op.create_table(
            "loy_referrals",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("referral_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "referrer_customer_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "referee_customer_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                unique=True,
                index=True,
            ),
            sa.Column("referral_code_used", sa.String(length=24), nullable=False, index=True),
            sa.Column("status", sa.String(length=30), nullable=False, index=True),
            sa.Column("referrer_bonus_coins", sa.Integer(), nullable=False),
            sa.Column("referee_bonus_coins", sa.Integer(), nullable=False),
            sa.Column("qualified_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "loy_vouchers"):
        op.create_table(
            "loy_vouchers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("voucher_code", sa.String(length=36), nullable=False, unique=True, index=True),
            sa.Column(
                "wallet_id",
                sa.Integer(),
                sa.ForeignKey("loy_wallets.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("voucher_type", sa.String(length=24), nullable=False, index=True),
            sa.Column("discount_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("min_order_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("valid_until", sa.Date(), nullable=False, index=True),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("redeemed_booking_id", sa.String(length=40), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "loy_vouchers",
        "loy_referrals",
        "loy_coin_transactions",
        "loy_wallets",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
