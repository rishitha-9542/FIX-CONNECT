"""
FIXCONNECT - AMC Contracts ORM Models
Defines AMCPlan, AMCSubscription, AMCVisitSchedule, and AMCRenewalEvent.
"""

import json
from datetime import datetime, timezone
from decimal import Decimal
from backend.extensions import db


def _utcnow_naive() -> datetime:
    """Returns a naive UTC datetime without deprecated utcnow()."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AMCPlan(db.Model):
    __tablename__ = 'amc_plans'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    plan_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    tier = db.Column(
        db.Enum('SILVER', 'GOLD', 'PLATINUM', 'INDUSTRIAL', name='amc_plan_tiers'),
        nullable=False,
        index=True,
    )
    device_category = db.Column(db.String(80), nullable=False, index=True)
    duration_months = db.Column(db.Integer, nullable=False)
    included_visits = db.Column(db.Integer, nullable=False)
    visit_frequency = db.Column(
        db.Enum('MONTHLY', 'QUARTERLY', 'BIANNUAL', name='amc_visit_frequencies'),
        nullable=False,
    )
    base_price = db.Column(db.Numeric(12, 2), nullable=False)
    gst_rate_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('18.00'))
    parts_discount_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('0.00'))
    priority_sla_hours = db.Column(db.Integer, nullable=False, default=24)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    features_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow_naive, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow_naive, onupdate=_utcnow_naive, nullable=False)

    subscriptions = db.relationship('AMCSubscription', backref='plan', lazy='dynamic')

    def parsed_features(self) -> list:
        if not self.features_json:
            return []
        try:
            parsed = json.loads(self.features_json)
            return parsed if isinstance(parsed, list) else [str(parsed)]
        except (TypeError, ValueError):
            return []

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'plan_code': self.plan_code,
            'name': self.name,
            'tier': self.tier,
            'device_category': self.device_category,
            'duration_months': self.duration_months,
            'included_visits': self.included_visits,
            'visit_frequency': self.visit_frequency,
            'base_price': float(self.base_price) if self.base_price is not None else 0.0,
            'gst_rate_pct': float(self.gst_rate_pct) if self.gst_rate_pct is not None else 18.0,
            'parts_discount_pct': float(self.parts_discount_pct) if self.parts_discount_pct is not None else 0.0,
            'priority_sla_hours': self.priority_sla_hours,
            'is_active': bool(self.is_active),
            'features': self.parsed_features(),
            'features_json': self.features_json,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class AMCSubscription(db.Model):
    __tablename__ = 'amc_subscriptions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    contract_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='RESTRICT'), nullable=False, index=True)
    plan_id = db.Column(db.Integer, db.ForeignKey('amc_plans.id', ondelete='RESTRICT'), nullable=False, index=True)
    appliance_label = db.Column(db.String(120), nullable=False)
    appliance_serial = db.Column(db.String(60), nullable=False, index=True)
    service_address = db.Column(db.Text, nullable=False)
    pincode = db.Column(db.String(10), nullable=False, index=True)
    start_date = db.Column(db.Date, nullable=False, index=True)
    end_date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(
        db.Enum(
            'PENDING_ACTIVATION',
            'ACTIVE',
            'PAUSED',
            'EXPIRED',
            'CANCELLED',
            name='amc_subscription_statuses',
        ),
        nullable=False,
        default='ACTIVE',
        index=True,
    )
    auto_renew = db.Column(db.Boolean, nullable=False, default=True)
    visits_total = db.Column(db.Integer, nullable=False)
    visits_remaining = db.Column(db.Integer, nullable=False)
    total_paid = db.Column(db.Numeric(12, 2), nullable=False)
    gst_paid = db.Column(db.Numeric(12, 2), nullable=False)
    cancelled_at = db.Column(db.DateTime, nullable=True)
    refund_amount = db.Column(db.Numeric(12, 2), nullable=True)
    cancellation_reason = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow_naive, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow_naive, onupdate=_utcnow_naive, nullable=False)

    customer = db.relationship('Customer', foreign_keys=[customer_id])
    visits = db.relationship(
        'AMCVisitSchedule',
        backref='subscription',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='AMCVisitSchedule.visit_sequence',
    )
    renewal_events = db.relationship(
        'AMCRenewalEvent',
        backref='subscription',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='AMCRenewalEvent.created_at',
    )

    def to_dict(self, include_visits: bool = False, include_events: bool = False) -> dict:
        payload = {
            'id': self.id,
            'contract_number': self.contract_number,
            'customer_id': self.customer_id,
            'customer_name': self.customer.name if self.customer else None,
            'plan_id': self.plan_id,
            'plan': self.plan.to_dict() if self.plan else None,
            'appliance_label': self.appliance_label,
            'appliance_serial': self.appliance_serial,
            'service_address': self.service_address,
            'pincode': self.pincode,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'status': self.status,
            'auto_renew': bool(self.auto_renew),
            'visits_total': self.visits_total,
            'visits_remaining': self.visits_remaining,
            'total_paid': float(self.total_paid) if self.total_paid is not None else 0.0,
            'gst_paid': float(self.gst_paid) if self.gst_paid is not None else 0.0,
            'cancelled_at': self.cancelled_at.isoformat() if self.cancelled_at else None,
            'refund_amount': float(self.refund_amount) if self.refund_amount is not None else None,
            'cancellation_reason': self.cancellation_reason,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_visits:
            payload['visits'] = [v.to_dict() for v in self.visits.all()]
        if include_events:
            payload['events'] = [e.to_dict() for e in self.renewal_events.all()]
        return payload


class AMCVisitSchedule(db.Model):
    __tablename__ = 'amc_visit_schedules'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    subscription_id = db.Column(
        db.Integer,
        db.ForeignKey('amc_subscriptions.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    visit_sequence = db.Column(db.Integer, nullable=False)
    scheduled_date = db.Column(db.Date, nullable=False, index=True)
    window_start_date = db.Column(db.Date, nullable=False)
    window_end_date = db.Column(db.Date, nullable=False)
    status = db.Column(
        db.Enum(
            'UPCOMING',
            'BOOKED',
            'COMPLETED',
            'MISSED',
            'SKIPPED',
            'CANCELLED',
            name='amc_visit_statuses',
        ),
        nullable=False,
        default='UPCOMING',
        index=True,
    )
    linked_booking_id = db.Column(db.String(40), nullable=True)
    assigned_technician_id = db.Column(db.Integer, nullable=True)
    inspection_notes = db.Column(db.Text, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow_naive, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'subscription_id': self.subscription_id,
            'visit_sequence': self.visit_sequence,
            'scheduled_date': self.scheduled_date.isoformat() if self.scheduled_date else None,
            'window_start_date': self.window_start_date.isoformat() if self.window_start_date else None,
            'window_end_date': self.window_end_date.isoformat() if self.window_end_date else None,
            'status': self.status,
            'linked_booking_id': self.linked_booking_id,
            'assigned_technician_id': self.assigned_technician_id,
            'inspection_notes': self.inspection_notes,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class AMCRenewalEvent(db.Model):
    __tablename__ = 'amc_renewal_events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    subscription_id = db.Column(
        db.Integer,
        db.ForeignKey('amc_subscriptions.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    event_type = db.Column(
        db.Enum(
            'ACTIVATED',
            'RENEWED',
            'UPGRADED',
            'PAUSED',
            'RESUMED',
            'CANCELLED',
            'EXPIRED',
            'SLA_CREDIT_ISSUED',
            name='amc_renewal_event_types',
        ),
        nullable=False,
        index=True,
    )
    previous_end_date = db.Column(db.Date, nullable=True)
    new_end_date = db.Column(db.Date, nullable=True)
    amount_delta = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    notes = db.Column(db.Text, nullable=True)
    actor_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow_naive, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'subscription_id': self.subscription_id,
            'event_type': self.event_type,
            'previous_end_date': self.previous_end_date.isoformat() if self.previous_end_date else None,
            'new_end_date': self.new_end_date.isoformat() if self.new_end_date else None,
            'amount_delta': float(self.amount_delta) if self.amount_delta is not None else 0.0,
            'notes': self.notes,
            'actor_user_id': self.actor_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
