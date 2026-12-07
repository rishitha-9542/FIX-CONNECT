"""
FIXCONNECT - Customer Referral Tiers ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class AmbassadorTierConfig(db.Model):
    __tablename__ = 'crt_ambassador_tiers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tier_code = db.Column(db.String(32), nullable=False, unique=True, index=True)
    title = db.Column(db.String(80), nullable=False)
    min_verified_referrals = db.Column(db.Integer, nullable=False, default=0)
    referrer_reward_inr = db.Column(db.Float, nullable=False, default=150.0)
    referee_reward_inr = db.Column(db.Float, nullable=False, default=100.0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            'id': self.id,
            'tier_code': self.tier_code,
            'title': self.title,
            'min_verified_referrals': self.min_verified_referrals,
            'referrer_reward_inr': round(float(self.referrer_reward_inr), 2),
            'referee_reward_inr': round(float(self.referee_reward_inr), 2),
            'is_active': bool(self.is_active),
        }


class CustomerReferralCode(db.Model):
    __tablename__ = 'crt_referral_links'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    referral_code = db.Column(db.String(32), nullable=False, unique=True, index=True)
    referrer_customer_id = db.Column(db.Integer, nullable=False, unique=True, index=True)
    tier_code = db.Column(db.String(32), nullable=False, default='BRONZE')
    verified_count = db.Column(db.Integer, nullable=False, default=0)
    total_earned_inr = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'referral_code': self.referral_code,
            'referrer_customer_id': self.referrer_customer_id,
            'tier_code': self.tier_code,
            'verified_count': self.verified_count,
            'total_earned_inr': round(float(self.total_earned_inr), 2),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ReferralAttributionEvent(db.Model):
    __tablename__ = 'crt_referral_attributions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    attr_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    referral_code_id = db.Column(
        db.Integer,
        db.ForeignKey('crt_referral_links.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    referee_customer_id = db.Column(db.Integer, nullable=False, unique=True, index=True)
    device_hash = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='PENDING_FIRST_JOB', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'attr_ref': self.attr_ref,
            'referral_code_id': self.referral_code_id,
            'referee_customer_id': self.referee_customer_id,
            'device_hash': self.device_hash,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ReferralRewardCredit(db.Model):
    __tablename__ = 'crt_wallet_rewards'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    reward_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    attribution_id = db.Column(
        db.Integer,
        db.ForeignKey('crt_referral_attributions.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    beneficiary_customer_id = db.Column(db.Integer, nullable=False, index=True)
    role_side = db.Column(db.String(16), nullable=False)
    amount_inr = db.Column(db.Float, nullable=False)
    credited_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'reward_ref': self.reward_ref,
            'attribution_id': self.attribution_id,
            'beneficiary_customer_id': self.beneficiary_customer_id,
            'role_side': self.role_side,
            'amount_inr': round(float(self.amount_inr), 2),
            'credited_at': self.credited_at.isoformat() if self.credited_at else None,
        }
