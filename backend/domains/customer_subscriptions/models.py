"""
FIXCONNECT - Customer Subscriptions ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class MembershipPlan(db.Model):
    __tablename__ = 'sub_membership_plans'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    plan_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    plan_name = db.Column(db.String(100), nullable=False)
    tier = db.Column(db.String(24), nullable=False, default='GOLD', index=True)
    billing_cycle = db.Column(db.String(16), nullable=False, default='ANNUAL')
    price_inr = db.Column(db.Float, nullable=False)
    free_inspections_quota = db.Column(db.Integer, nullable=False, default=4)
    annual_coverage_cap_inr = db.Column(db.Float, nullable=False, default=5000.0)
    labor_discount_pct = db.Column(db.Float, nullable=False, default=15.0)
    priority_sla_hours = db.Column(db.Integer, nullable=False, default=4)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'plan_code': self.plan_code,
            'plan_name': self.plan_name,
            'tier': self.tier,
            'billing_cycle': self.billing_cycle,
            'price_inr': round(float(self.price_inr), 2),
            'free_inspections_quota': self.free_inspections_quota,
            'annual_coverage_cap_inr': round(float(self.annual_coverage_cap_inr), 2),
            'labor_discount_pct': round(float(self.labor_discount_pct), 2),
            'priority_sla_hours': self.priority_sla_hours,
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class CustomerSubscription(db.Model):
    __tablename__ = 'sub_customer_subscriptions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    subscription_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    plan_id = db.Column(
        db.Integer,
        db.ForeignKey('sub_membership_plans.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )
    status = db.Column(db.String(24), nullable=False, default='ACTIVE', index=True)
    start_date = db.Column(db.String(10), nullable=False)
    renewal_date = db.Column(db.String(10), nullable=False, index=True)
    inspections_used = db.Column(db.Integer, nullable=False, default=0)
    coverage_claimed_inr = db.Column(db.Float, nullable=False, default=0.0)
    auto_renew = db.Column(db.Boolean, nullable=False, default=True)
    dunning_stage = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'subscription_ref': self.subscription_ref,
            'customer_id': self.customer_id,
            'plan_id': self.plan_id,
            'status': self.status,
            'start_date': self.start_date,
            'renewal_date': self.renewal_date,
            'inspections_used': self.inspections_used,
            'coverage_claimed_inr': round(float(self.coverage_claimed_inr), 2),
            'auto_renew': bool(self.auto_renew),
            'dunning_stage': self.dunning_stage,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class SubscriptionBenefitRedemption(db.Model):
    __tablename__ = 'sub_benefit_redemptions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    redemption_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    subscription_id = db.Column(
        db.Integer,
        db.ForeignKey('sub_customer_subscriptions.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    booking_id = db.Column(db.Integer, nullable=False, index=True)
    benefit_type = db.Column(db.String(32), nullable=False)
    discount_inr = db.Column(db.Float, nullable=False)
    notes = db.Column(db.String(240), nullable=True)
    redeemed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'redemption_ref': self.redemption_ref,
            'subscription_id': self.subscription_id,
            'booking_id': self.booking_id,
            'benefit_type': self.benefit_type,
            'discount_inr': round(float(self.discount_inr), 2),
            'notes': self.notes,
            'redeemed_at': self.redeemed_at.isoformat() if self.redeemed_at else None,
        }


class SubscriptionDunningAttempt(db.Model):
    __tablename__ = 'sub_dunning_attempts'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    attempt_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    subscription_id = db.Column(
        db.Integer,
        db.ForeignKey('sub_customer_subscriptions.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    attempt_number = db.Column(db.Integer, nullable=False)
    channel = db.Column(db.String(16), nullable=False, default='WHATSAPP')
    status = db.Column(db.String(24), nullable=False, default='SENT', index=True)
    amount_due_inr = db.Column(db.Float, nullable=False)
    grace_until = db.Column(db.String(10), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'attempt_ref': self.attempt_ref,
            'subscription_id': self.subscription_id,
            'attempt_number': self.attempt_number,
            'channel': self.channel,
            'status': self.status,
            'amount_due_inr': round(float(self.amount_due_inr), 2),
            'grace_until': self.grace_until,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
