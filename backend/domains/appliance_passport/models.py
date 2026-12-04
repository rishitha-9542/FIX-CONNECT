"""
FIXCONNECT - Appliance Lifecycle & Digital Passport ORM Models
"""

from datetime import datetime, timezone
from decimal import Decimal
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


APPLIANCE_STATUSES = ('ACTIVE', 'TRANSFERRED', 'RECYCLED_EWASTE', 'TRADED_IN')
SERVICE_EVENT_TYPES = (
    'ROUTINE_PM',
    'REPAIR',
    'PART_REPLACEMENT',
    'SAFETY_AUDIT',
    'OWNERSHIP_TRANSFER',
    'TRADE_IN_VALUATION',
    'EWASTE_RECYCLE',
)
QUOTE_STATUSES = ('QUOTED', 'ACCEPTED', 'COMPLETED', 'EXPIRED')


class CustomerAppliance(db.Model):
    __tablename__ = 'customer_appliances'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    passport_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='CASCADE'), nullable=False, index=True)
    nickname = db.Column(db.String(120), nullable=False)
    device_category = db.Column(db.String(80), nullable=False, index=True)
    brand = db.Column(db.String(80), nullable=False)
    model_number = db.Column(db.String(100), nullable=False)
    serial_number = db.Column(db.String(80), unique=True, nullable=False, index=True)
    purchase_date = db.Column(db.Date, nullable=False)
    purchase_price = db.Column(db.Numeric(12, 2), nullable=False)
    warranty_months = db.Column(db.Integer, nullable=False, default=12)
    energy_star_rating = db.Column(db.Integer, nullable=False, default=4)
    health_score = db.Column(db.Integer, nullable=False, default=100)
    cumulative_repair_spend = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    service_count = db.Column(db.Integer, nullable=False, default=0)
    last_serviced_on = db.Column(db.Date, nullable=True)
    status = db.Column(
        db.Enum(*APPLIANCE_STATUSES, name='customer_appliance_statuses'),
        nullable=False,
        default='ACTIVE',
        index=True,
    )
    pincode = db.Column(db.String(6), nullable=True, index=True)
    water_tds_ppm = db.Column(db.Integer, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    service_events = db.relationship(
        'ApplianceServiceEvent',
        backref='appliance',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='ApplianceServiceEvent.event_date.desc()',
    )
    transfers = db.relationship(
        'ApplianceOwnershipTransfer',
        backref='appliance',
        lazy='dynamic',
        cascade='all, delete-orphan',
    )
    trade_in_quotes = db.relationship(
        'EWasteTradeInQuote',
        backref='appliance',
        lazy='dynamic',
        cascade='all, delete-orphan',
    )

    def to_dict(self, include_history: bool = False) -> dict:
        out = {
            'id': self.id,
            'passport_code': self.passport_code,
            'customer_id': self.customer_id,
            'nickname': self.nickname,
            'device_category': self.device_category,
            'brand': self.brand,
            'model_number': self.model_number,
            'serial_number': self.serial_number,
            'purchase_date': self.purchase_date.isoformat() if self.purchase_date else None,
            'purchase_price': float(self.purchase_price or 0),
            'warranty_months': self.warranty_months,
            'energy_star_rating': self.energy_star_rating,
            'health_score': self.health_score,
            'cumulative_repair_spend': float(self.cumulative_repair_spend or 0),
            'service_count': self.service_count,
            'last_serviced_on': self.last_serviced_on.isoformat() if self.last_serviced_on else None,
            'status': self.status,
            'pincode': self.pincode,
            'water_tds_ppm': self.water_tds_ppm,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_history:
            out['service_events'] = [e.to_dict() for e in self.service_events.all()]
            out['transfers'] = [t.to_dict() for t in self.transfers.all()]
            out['trade_in_quotes'] = [q.to_dict() for q in self.trade_in_quotes.all()]
        return out


class ApplianceServiceEvent(db.Model):
    __tablename__ = 'appliance_service_events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    appliance_id = db.Column(
        db.Integer,
        db.ForeignKey('customer_appliances.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    booking_id = db.Column(db.String(40), nullable=True, index=True)
    event_type = db.Column(
        db.Enum(*SERVICE_EVENT_TYPES, name='appliance_service_event_types'),
        nullable=False,
        index=True,
    )
    event_date = db.Column(db.Date, nullable=False, index=True)
    repair_cost = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    health_score_after = db.Column(db.Integer, nullable=False)
    technician_notes = db.Column(db.Text, nullable=True)
    actor_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'appliance_id': self.appliance_id,
            'booking_id': self.booking_id,
            'event_type': self.event_type,
            'event_date': self.event_date.isoformat() if self.event_date else None,
            'repair_cost': float(self.repair_cost or 0),
            'health_score_after': self.health_score_after,
            'technician_notes': self.technician_notes,
            'actor_user_id': self.actor_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ApplianceOwnershipTransfer(db.Model):
    __tablename__ = 'appliance_ownership_transfers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    transfer_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    appliance_id = db.Column(
        db.Integer,
        db.ForeignKey('customer_appliances.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    from_customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='RESTRICT'), nullable=False, index=True)
    to_customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='RESTRICT'), nullable=False, index=True)
    resale_verified = db.Column(db.Boolean, nullable=False, default=True)
    notes = db.Column(db.Text, nullable=True)
    transferred_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'transfer_code': self.transfer_code,
            'appliance_id': self.appliance_id,
            'from_customer_id': self.from_customer_id,
            'to_customer_id': self.to_customer_id,
            'resale_verified': bool(self.resale_verified),
            'notes': self.notes,
            'transferred_at': self.transferred_at.isoformat() if self.transferred_at else None,
        }


class EWasteTradeInQuote(db.Model):
    __tablename__ = 'ewaste_trade_in_quotes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    quote_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    appliance_id = db.Column(
        db.Integer,
        db.ForeignKey('customer_appliances.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='CASCADE'), nullable=False, index=True)
    age_years = db.Column(db.Numeric(4, 1), nullable=False)
    repair_to_value_ratio = db.Column(db.Numeric(6, 4), nullable=False)
    ber_triggered = db.Column(db.Boolean, nullable=False, default=False)
    trade_in_value = db.Column(db.Numeric(12, 2), nullable=False)
    ewaste_recycling_bonus = db.Column(db.Numeric(12, 2), nullable=False)
    total_credit = db.Column(db.Numeric(12, 2), nullable=False)
    certificate_hash = db.Column(db.String(64), nullable=False)
    status = db.Column(
        db.Enum(*QUOTE_STATUSES, name='trade_in_quote_statuses'),
        nullable=False,
        default='QUOTED',
        index=True,
    )
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'quote_code': self.quote_code,
            'appliance_id': self.appliance_id,
            'customer_id': self.customer_id,
            'age_years': float(self.age_years or 0),
            'repair_to_value_ratio': float(self.repair_to_value_ratio or 0),
            'ber_triggered': bool(self.ber_triggered),
            'trade_in_value': float(self.trade_in_value or 0),
            'ewaste_recycling_bonus': float(self.ewaste_recycling_bonus or 0),
            'total_credit': float(self.total_credit or 0),
            'certificate_hash': self.certificate_hash,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
