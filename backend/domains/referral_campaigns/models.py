"""
FIXCONNECT - Referral & Promotional Campaigns ORM Models
Tables prefixed with `cmp_` for promotional campaigns, coupon codes, and redemption audit logs.
"""

from datetime import datetime, timezone
from decimal import Decimal
import json

from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


CAMPAIGN_CHANNELS = (
    'FESTIVAL_SEASON',
    'GEO_TARGETED',
    'WINBACK',
    'NEW_USER',
    'APP_EXCLUSIVE',
)
DISCOUNT_TYPES = ('FLAT_INR', 'PERCENTAGE')
CAMPAIGN_STATUSES = ('DRAFT', 'ACTIVE', 'PAUSED', 'EXHAUSTED', 'EXPIRED')


def _parse_json_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(item).strip() for item in parsed if str(item).strip()]
    except (TypeError, ValueError):
        pass
    return []


class PromoCampaign(db.Model):
    __tablename__ = 'cmp_promo_campaigns'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    campaign_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    channel = db.Column(
        db.Enum(*CAMPAIGN_CHANNELS, name='cmp_campaign_channels'),
        nullable=False,
        default='FESTIVAL_SEASON',
        index=True,
    )
    discount_type = db.Column(
        db.Enum(*DISCOUNT_TYPES, name='cmp_discount_types'),
        nullable=False,
    )
    discount_value = db.Column(db.Numeric(10, 2), nullable=False)
    max_discount_inr = db.Column(db.Numeric(10, 2), nullable=True)
    min_order_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    allowed_cities_json = db.Column(db.Text, nullable=False, default='[]')
    allowed_categories_json = db.Column(db.Text, nullable=False, default='[]')
    total_budget_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('50000.00'))
    consumed_budget_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    max_global_uses = db.Column(db.Integer, nullable=False, default=500)
    current_global_uses = db.Column(db.Integer, nullable=False, default=0)
    max_uses_per_customer = db.Column(db.Integer, nullable=False, default=1)
    valid_from = db.Column(db.DateTime, nullable=False, default=_utcnow)
    valid_to = db.Column(db.DateTime, nullable=False)
    status = db.Column(
        db.Enum(*CAMPAIGN_STATUSES, name='cmp_campaign_statuses'),
        nullable=False,
        default='DRAFT',
        index=True,
    )
    created_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    coupons = db.relationship(
        'CampaignCouponCode',
        backref='campaign',
        lazy='dynamic',
        cascade='all, delete-orphan',
    )
    redemptions = db.relationship(
        'PromoRedemptionLog',
        backref='campaign',
        lazy='dynamic',
        cascade='all, delete-orphan',
    )

    @property
    def allowed_cities(self) -> list[str]:
        return _parse_json_list(self.allowed_cities_json)

    @property
    def allowed_categories(self) -> list[str]:
        return _parse_json_list(self.allowed_categories_json)

    def to_dict(self, include_coupons: bool = True) -> dict:
        total_budget = Decimal(str(self.total_budget_inr or 0))
        consumed_budget = Decimal(str(self.consumed_budget_inr or 0))
        remaining_budget = max(Decimal('0.00'), total_budget - consumed_budget)
        remaining_uses = max(0, int(self.max_global_uses or 0) - int(self.current_global_uses or 0))
        utilization_pct = (
            float((consumed_budget / total_budget * Decimal('100.00')).quantize(Decimal('0.01')))
            if total_budget > Decimal('0.00')
            else 0.0
        )

        payload = {
            'id': self.id,
            'campaign_code': self.campaign_code,
            'name': self.name,
            'channel': self.channel,
            'discount_type': self.discount_type,
            'discount_value': float(self.discount_value or 0),
            'max_discount_inr': float(self.max_discount_inr) if self.max_discount_inr is not None else None,
            'min_order_inr': float(self.min_order_inr or 0),
            'allowed_cities': self.allowed_cities,
            'allowed_categories': self.allowed_categories,
            'total_budget_inr': float(total_budget),
            'consumed_budget_inr': float(consumed_budget),
            'remaining_budget_inr': float(remaining_budget),
            'budget_utilization_pct': utilization_pct,
            'max_global_uses': int(self.max_global_uses or 0),
            'current_global_uses': int(self.current_global_uses or 0),
            'remaining_global_uses': remaining_uses,
            'max_uses_per_customer': int(self.max_uses_per_customer or 0),
            'valid_from': self.valid_from.isoformat() if self.valid_from else None,
            'valid_to': self.valid_to.isoformat() if self.valid_to else None,
            'status': self.status,
            'created_by_user_id': self.created_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if include_coupons:
            payload['coupons'] = [
                c.to_dict() for c in self.coupons.order_by(CampaignCouponCode.id.asc()).all()
            ]
        return payload


class CampaignCouponCode(db.Model):
    __tablename__ = 'cmp_coupon_codes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    coupon_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    campaign_id = db.Column(
        db.Integer,
        db.ForeignKey('cmp_promo_campaigns.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    usage_count = db.Column(db.Integer, nullable=False, default=0)
    active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'coupon_code': self.coupon_code,
            'campaign_id': self.campaign_id,
            'usage_count': int(self.usage_count or 0),
            'active': bool(self.active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class PromoRedemptionLog(db.Model):
    __tablename__ = 'cmp_redemption_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    redemption_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    campaign_id = db.Column(
        db.Integer,
        db.ForeignKey('cmp_promo_campaigns.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    coupon_code = db.Column(db.String(48), nullable=False, index=True)
    customer_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    booking_id = db.Column(db.Integer, nullable=True, index=True)
    city = db.Column(db.String(100), nullable=True, index=True)
    appliance_category = db.Column(db.String(100), nullable=True, index=True)
    order_amount_inr = db.Column(db.Numeric(12, 2), nullable=False)
    discount_applied_inr = db.Column(db.Numeric(10, 2), nullable=False)
    redeemed_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    def to_dict(self) -> dict:
        order_amt = Decimal(str(self.order_amount_inr or 0))
        disc_amt = Decimal(str(self.discount_applied_inr or 0))
        net_paid = max(Decimal('0.00'), order_amt - disc_amt)
        return {
            'id': self.id,
            'redemption_ref': self.redemption_ref,
            'campaign_id': self.campaign_id,
            'campaign_code': self.campaign.campaign_code if self.campaign else None,
            'channel': self.campaign.channel if self.campaign else None,
            'coupon_code': self.coupon_code,
            'customer_id': self.customer_id,
            'booking_id': self.booking_id,
            'city': self.city,
            'appliance_category': self.appliance_category,
            'order_amount_inr': float(order_amt),
            'discount_applied_inr': float(disc_amt),
            'net_payable_inr': float(net_paid),
            'redeemed_at': self.redeemed_at.isoformat() if self.redeemed_at else None,
        }
