"""
FIXCONNECT - Customer Loyalty, Coins, Referrals & Vouchers ORM Models
"""

from datetime import datetime, timezone
from decimal import Decimal
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


LOYALTY_TIERS = ('BRONZE', 'SILVER', 'GOLD', 'PLATINUM')
COIN_TXN_TYPES = (
    'SIGNUP_BONUS',
    'BOOKING_EARN',
    'REFERRAL_REWARD',
    'BIRTHDAY_GIFT',
    'INVOICE_REDEEM',
    'COIN_EXPIRY',
    'ADMIN_ADJUST',
)
REFERRAL_STATUSES = (
    'REGISTERED',
    'FIRST_JOB_QUALIFIED',
    'REWARDED',
    'REJECTED_SELF',
)
VOUCHER_TYPES = ('BIRTHDAY', 'TIER_UPGRADE', 'MILESTONE')
VOUCHER_STATUSES = ('ISSUED', 'REDEEMED', 'EXPIRED')


class LoyaltyWallet(db.Model):
    __tablename__ = 'loy_wallets'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    customer_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        unique=True,
        nullable=False,
        index=True,
    )
    coin_balance = db.Column(db.Integer, nullable=False, default=0)
    lifetime_earned_coins = db.Column(db.Integer, nullable=False, default=0)
    tier = db.Column(
        db.Enum(*LOYALTY_TIERS, name='loy_wallet_tiers'),
        nullable=False,
        default='BRONZE',
        index=True,
    )
    referral_code = db.Column(db.String(24), unique=True, nullable=False, index=True)
    birth_month = db.Column(db.Integer, nullable=True)
    active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    transactions = db.relationship(
        'CoinLedgerTransaction',
        backref='wallet',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='CoinLedgerTransaction.id.desc()',
    )
    vouchers = db.relationship(
        'RewardVoucher',
        backref='wallet',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='RewardVoucher.id.desc()',
    )

    def to_dict(self, include_ledger: bool = False, include_vouchers: bool = False) -> dict:
        data = {
            'id': self.id,
            'customer_id': self.customer_id,
            'coin_balance': int(self.coin_balance or 0),
            'lifetime_earned_coins': int(self.lifetime_earned_coins or 0),
            'tier': self.tier,
            'referral_code': self.referral_code,
            'birth_month': self.birth_month,
            'active': bool(self.active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_ledger:
            data['transactions'] = [t.to_dict() for t in self.transactions.all()]
        if include_vouchers:
            data['vouchers'] = [v.to_dict() for v in self.vouchers.all()]
        return data


class CoinLedgerTransaction(db.Model):
    __tablename__ = 'loy_coin_transactions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    txn_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    wallet_id = db.Column(
        db.Integer,
        db.ForeignKey('loy_wallets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    txn_type = db.Column(
        db.Enum(*COIN_TXN_TYPES, name='loy_coin_txn_types'),
        nullable=False,
        index=True,
    )
    delta_coins = db.Column(db.Integer, nullable=False)
    balance_after = db.Column(db.Integer, nullable=False)
    reference_booking_id = db.Column(db.String(40), nullable=True, index=True)
    description = db.Column(db.String(255), nullable=True)
    expires_on = db.Column(db.Date, nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'txn_ref': self.txn_ref,
            'wallet_id': self.wallet_id,
            'txn_type': self.txn_type,
            'delta_coins': int(self.delta_coins or 0),
            'balance_after': int(self.balance_after or 0),
            'reference_booking_id': self.reference_booking_id,
            'description': self.description,
            'expires_on': self.expires_on.isoformat() if self.expires_on else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ReferralAttribution(db.Model):
    __tablename__ = 'loy_referrals'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    referral_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    referrer_customer_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    referee_customer_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        unique=True,
        nullable=False,
        index=True,
    )
    referral_code_used = db.Column(db.String(24), nullable=False, index=True)
    status = db.Column(
        db.Enum(*REFERRAL_STATUSES, name='loy_referral_statuses'),
        nullable=False,
        default='REGISTERED',
        index=True,
    )
    referrer_bonus_coins = db.Column(db.Integer, nullable=False, default=0)
    referee_bonus_coins = db.Column(db.Integer, nullable=False, default=0)
    qualified_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'referral_ref': self.referral_ref,
            'referrer_customer_id': self.referrer_customer_id,
            'referee_customer_id': self.referee_customer_id,
            'referral_code_used': self.referral_code_used,
            'status': self.status,
            'referrer_bonus_coins': int(self.referrer_bonus_coins or 0),
            'referee_bonus_coins': int(self.referee_bonus_coins or 0),
            'qualified_at': self.qualified_at.isoformat() if self.qualified_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class RewardVoucher(db.Model):
    __tablename__ = 'loy_vouchers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    voucher_code = db.Column(db.String(36), unique=True, nullable=False, index=True)
    wallet_id = db.Column(
        db.Integer,
        db.ForeignKey('loy_wallets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    voucher_type = db.Column(
        db.Enum(*VOUCHER_TYPES, name='loy_voucher_types'),
        nullable=False,
        index=True,
    )
    discount_inr = db.Column(db.Numeric(10, 2), nullable=False)
    min_order_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    valid_until = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(
        db.Enum(*VOUCHER_STATUSES, name='loy_voucher_statuses'),
        nullable=False,
        default='ISSUED',
        index=True,
    )
    redeemed_booking_id = db.Column(db.String(40), nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'voucher_code': self.voucher_code,
            'wallet_id': self.wallet_id,
            'voucher_type': self.voucher_type,
            'discount_inr': float(self.discount_inr or 0),
            'min_order_inr': float(self.min_order_inr or 0),
            'valid_until': self.valid_until.isoformat() if self.valid_until else None,
            'status': self.status,
            'redeemed_booking_id': self.redeemed_booking_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
