"""
FIXCONNECT - Promo Budget Controls ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class PromoCampaignCap(db.Model):
    __tablename__ = 'pbc_campaign_caps'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    campaign_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    city_code = db.Column(db.String(24), nullable=False, index=True)
    budget_limit_inr = db.Column(db.Float, nullable=False)
    spent_inr = db.Column(db.Float, nullable=False, default=0.0)
    min_roas_target = db.Column(db.Float, nullable=False, default=1.5)
    status = db.Column(db.String(24), nullable=False, default='ACTIVE', index=True)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'campaign_code': self.campaign_code,
            'city_code': self.city_code,
            'budget_limit_inr': round(float(self.budget_limit_inr), 2),
            'spent_inr': round(float(self.spent_inr), 2),
            'min_roas_target': round(float(self.min_roas_target), 2),
            'status': self.status,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class PromoBurnLedger(db.Model):
    __tablename__ = 'pbc_burn_ledger'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    burn_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    campaign_id = db.Column(
        db.Integer,
        db.ForeignKey('pbc_campaign_caps.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    booking_ref = db.Column(db.String(48), nullable=False)
    discount_inr = db.Column(db.Float, nullable=False)
    revenue_attributed_inr = db.Column(db.Float, nullable=False)
    recorded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'burn_ref': self.burn_ref,
            'campaign_id': self.campaign_id,
            'booking_ref': self.booking_ref,
            'discount_inr': round(float(self.discount_inr), 2),
            'revenue_attributed_inr': round(float(self.revenue_attributed_inr), 2),
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }


class CircuitBreakerTrip(db.Model):
    __tablename__ = 'pbc_circuit_trips'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    trip_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    campaign_id = db.Column(
        db.Integer,
        db.ForeignKey('pbc_campaign_caps.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    reason = db.Column(db.String(140), nullable=False)
    tripped_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'trip_ref': self.trip_ref,
            'campaign_id': self.campaign_id,
            'reason': self.reason,
            'tripped_at': self.tripped_at.isoformat() if self.tripped_at else None,
        }


class CouponLockRule(db.Model):
    __tablename__ = 'pbc_coupon_locks'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    campaign_id = db.Column(
        db.Integer,
        db.ForeignKey('pbc_campaign_caps.id', ondelete='CASCADE'),
        nullable=False,
        unique=True,
        index=True,
    )
    coupon_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    is_locked = db.Column(db.Boolean, nullable=False, default=False)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'campaign_id': self.campaign_id,
            'coupon_code': self.coupon_code,
            'is_locked': bool(self.is_locked),
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
