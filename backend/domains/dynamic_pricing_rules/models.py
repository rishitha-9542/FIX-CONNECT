"""
FIXCONNECT - Dynamic Pricing Rules ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class DynamicPricingRule(db.Model):
    __tablename__ = 'dpr_pricing_rules'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rule_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    zone_code = db.Column(db.String(32), nullable=False, index=True)
    device_category = db.Column(db.String(48), nullable=False, index=True)
    season_tag = db.Column(db.String(24), nullable=False, default='STANDARD')
    time_band = db.Column(db.String(24), nullable=False, default='STANDARD')
    multiplier = db.Column(db.Float, nullable=False, default=1.0)
    flat_rebate_inr = db.Column(db.Float, nullable=False, default=0.0)
    max_inspection_fee_inr = db.Column(db.Float, nullable=False, default=199.0)
    priority_order = db.Column(db.Integer, nullable=False, default=100)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'rule_code': self.rule_code,
            'zone_code': self.zone_code,
            'device_category': self.device_category,
            'season_tag': self.season_tag,
            'time_band': self.time_band,
            'multiplier': round(float(self.multiplier), 3),
            'flat_rebate_inr': round(float(self.flat_rebate_inr), 2),
            'max_inspection_fee_inr': round(float(self.max_inspection_fee_inr), 2),
            'priority_order': self.priority_order,
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class PricingRebateVoucher(db.Model):
    __tablename__ = 'dpr_rebate_vouchers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    voucher_code = db.Column(db.String(32), nullable=False, unique=True, index=True)
    beneficiary_segment = db.Column(db.String(32), nullable=False, index=True)
    discount_pct = db.Column(db.Float, nullable=False, default=10.0)
    max_discount_inr = db.Column(db.Float, nullable=False, default=300.0)
    min_labor_inr = db.Column(db.Float, nullable=False, default=400.0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'voucher_code': self.voucher_code,
            'beneficiary_segment': self.beneficiary_segment,
            'discount_pct': round(float(self.discount_pct), 2),
            'max_discount_inr': round(float(self.max_discount_inr), 2),
            'min_labor_inr': round(float(self.min_labor_inr), 2),
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class PricingQuoteSimulation(db.Model):
    __tablename__ = 'dpr_quote_simulations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    quote_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    zone_code = db.Column(db.String(32), nullable=False, index=True)
    device_category = db.Column(db.String(48), nullable=False)
    base_labor_inr = db.Column(db.Float, nullable=False)
    booking_fee_inr = db.Column(db.Float, nullable=False, default=0.0)
    inspection_fee_inr = db.Column(db.Float, nullable=False, default=199.0)
    applied_multiplier = db.Column(db.Float, nullable=False)
    rebate_inr = db.Column(db.Float, nullable=False, default=0.0)
    final_estimate_inr = db.Column(db.Float, nullable=False)
    rule_id = db.Column(
        db.Integer,
        db.ForeignKey('dpr_pricing_rules.id', ondelete='SET NULL'),
        nullable=True,
    )
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'quote_ref': self.quote_ref,
            'zone_code': self.zone_code,
            'device_category': self.device_category,
            'base_labor_inr': round(float(self.base_labor_inr), 2),
            'booking_fee_inr': round(float(self.booking_fee_inr), 2),
            'inspection_fee_inr': round(float(self.inspection_fee_inr), 2),
            'applied_multiplier': round(float(self.applied_multiplier), 3),
            'rebate_inr': round(float(self.rebate_inr), 2),
            'final_estimate_inr': round(float(self.final_estimate_inr), 2),
            'rule_id': self.rule_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class PricingSurgeOverride(db.Model):
    __tablename__ = 'dpr_surge_overrides'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    override_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    zone_code = db.Column(db.String(32), nullable=False, index=True)
    capped_multiplier = db.Column(db.Float, nullable=False, default=1.15)
    reason = db.Column(db.String(200), nullable=False)
    approved_by_admin_id = db.Column(db.Integer, nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'override_ref': self.override_ref,
            'zone_code': self.zone_code,
            'capped_multiplier': round(float(self.capped_multiplier), 3),
            'reason': self.reason,
            'approved_by_admin_id': self.approved_by_admin_id,
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
