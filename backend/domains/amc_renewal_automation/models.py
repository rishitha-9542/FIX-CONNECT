"""
FIXCONNECT - AMC Renewal Automation ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class AmcRenewalRule(db.Model):
    __tablename__ = 'amc_renewal_rules'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rule_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    min_appliances = db.Column(db.Integer, nullable=False, default=1)
    early_bird_days = db.Column(db.Integer, nullable=False, default=15)
    loyalty_discount_pct = db.Column(db.Float, nullable=False, default=10.0)
    multi_unit_bonus_pct = db.Column(db.Float, nullable=False, default=5.0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            'id': self.id,
            'rule_code': self.rule_code,
            'min_appliances': self.min_appliances,
            'early_bird_days': self.early_bird_days,
            'loyalty_discount_pct': round(float(self.loyalty_discount_pct), 2),
            'multi_unit_bonus_pct': round(float(self.multi_unit_bonus_pct), 2),
            'is_active': bool(self.is_active),
        }


class AmcExpirationCandidate(db.Model):
    __tablename__ = 'amc_expiration_candidates'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    candidate_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    contract_ref = db.Column(db.String(48), nullable=False, index=True)
    appliance_count = db.Column(db.Integer, nullable=False, default=1)
    days_to_expiry = db.Column(db.Integer, nullable=False)
    base_renewal_inr = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(24), nullable=False, default='PENDING_QUOTE', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'candidate_ref': self.candidate_ref,
            'customer_id': self.customer_id,
            'contract_ref': self.contract_ref,
            'appliance_count': self.appliance_count,
            'days_to_expiry': self.days_to_expiry,
            'base_renewal_inr': round(float(self.base_renewal_inr), 2),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class AmcRenewalQuote(db.Model):
    __tablename__ = 'amc_renewal_quotes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    quote_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    candidate_id = db.Column(
        db.Integer,
        db.ForeignKey('amc_expiration_candidates.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    discount_pct = db.Column(db.Float, nullable=False)
    quoted_total_inr = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(24), nullable=False, default='SENT', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'quote_ref': self.quote_ref,
            'candidate_id': self.candidate_id,
            'discount_pct': round(float(self.discount_pct), 2),
            'quoted_total_inr': round(float(self.quoted_total_inr), 2),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class AmcRenewalConversionLog(db.Model):
    __tablename__ = 'amc_conversion_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    conv_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    quote_id = db.Column(
        db.Integer,
        db.ForeignKey('amc_renewal_quotes.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    payment_ref = db.Column(db.String(48), nullable=False)
    collected_inr = db.Column(db.Float, nullable=False)
    converted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'conv_ref': self.conv_ref,
            'quote_id': self.quote_id,
            'payment_ref': self.payment_ref,
            'collected_inr': round(float(self.collected_inr), 2),
            'converted_at': self.converted_at.isoformat() if self.converted_at else None,
        }
