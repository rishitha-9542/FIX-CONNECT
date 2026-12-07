"""Add customer referral ambassador tiers, links, attributions & reward credit tables

Revision ID: 20261207_63
Revises: 20261207_62
Create Date: 2026-12-07 17:34:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_63"
down_revision = "20261207_62"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "crt_ambassador_tiers"):
        op.create_table(
            "crt_ambassador_tiers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("tier_code", sa.String(length=32), nullable=False, unique=True, index=True),
            sa.Column("title", sa.String(length=80), nullable=False),
            sa.Column("min_verified_referrals", sa.Integer(), nullable=False),
            sa.Column("referrer_reward_inr", sa.Float(), nullable=False),
            sa.Column("referee_reward_inr", sa.Float(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
        )

    if not _table_exists(bind, "crt_referral_links"):
        op.create_table(
            "crt_referral_links",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("referral_code", sa.String(length=32), nullable=False, unique=True, index=True),
            sa.Column("referrer_customer_id", sa.Integer(), nullable=False, unique=True, index=True),
            sa.Column("tier_code", sa.String(length=32), nullable=False),
            sa.Column("verified_count", sa.Integer(), nullable=False),
            sa.Column("total_earned_inr", sa.Float(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "crt_referral_attributions"):
        op.create_table(
            "crt_referral_attributions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("attr_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("referral_code_id", sa.Integer(), sa.ForeignKey("crt_referral_links.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("referee_customer_id", sa.Integer(), nullable=False, unique=True, index=True),
            sa.Column("device_hash", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "crt_wallet_rewards"):
        op.create_table(
            "crt_wallet_rewards",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("reward_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("attribution_id", sa.Integer(), sa.ForeignKey("crt_referral_attributions.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("beneficiary_customer_id", sa.Integer(), nullable=False, index=True),
            sa.Column("role_side", sa.String(length=16), nullable=False),
            sa.Column("amount_inr", sa.Float(), nullable=False),
            sa.Column("credited_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "crt_wallet_rewards",
        "crt_referral_attributions",
        "crt_referral_links",
        "crt_ambassador_tiers",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
