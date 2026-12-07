"""
FIXCONNECT - Slot Surge Throttling ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class SlotCapacityGate(db.Model):
    __tablename__ = 'sst_capacity_gates'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    gate_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    hub_code = db.Column(db.String(32), nullable=False, index=True)
    slot_window = db.Column(db.String(32), nullable=False)
    max_bookings = db.Column(db.Integer, nullable=False, default=10)
    booked_count = db.Column(db.Integer, nullable=False, default=0)
    throttle_mode = db.Column(db.String(24), nullable=False, default='NORMAL', index=True)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'gate_ref': self.gate_ref,
            'hub_code': self.hub_code,
            'slot_window': self.slot_window,
            'max_bookings': self.max_bookings,
            'booked_count': self.booked_count,
            'throttle_mode': self.throttle_mode,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class OverflowWaitlistEntry(db.Model):
    __tablename__ = 'sst_overflow_queue'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    waitlist_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    gate_id = db.Column(
        db.Integer,
        db.ForeignKey('sst_capacity_gates.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    user_id = db.Column(db.Integer, nullable=False, index=True)
    booking_ref = db.Column(db.String(48), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='QUEUED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'waitlist_ref': self.waitlist_ref,
            'gate_id': self.gate_id,
            'user_id': self.user_id,
            'booking_ref': self.booking_ref,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class RescheduleIncentiveVoucher(db.Model):
    __tablename__ = 'sst_reschedule_vouchers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    voucher_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    waitlist_id = db.Column(
        db.Integer,
        db.ForeignKey('sst_overflow_queue.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    user_id = db.Column(db.Integer, nullable=False, index=True)
    discount_inr = db.Column(db.Float, nullable=False, default=100.0)
    booking_fee_inr = db.Column(db.Float, nullable=False, default=0.0)
    redeemed = db.Column(db.Boolean, nullable=False, default=False)
    issued_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'voucher_code': self.voucher_code,
            'waitlist_id': self.waitlist_id,
            'user_id': self.user_id,
            'discount_inr': round(float(self.discount_inr), 2),
            'booking_fee_inr': round(float(self.booking_fee_inr), 2),
            'redeemed': bool(self.redeemed),
            'issued_at': self.issued_at.isoformat() if self.issued_at else None,
        }


class HubLoadShedEvent(db.Model):
    __tablename__ = 'sst_load_shed_events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    event_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    gate_id = db.Column(
        db.Integer,
        db.ForeignKey('sst_capacity_gates.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    reason = db.Column(db.String(120), nullable=False)
    triggered_by = db.Column(db.String(40), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'event_ref': self.event_ref,
            'gate_id': self.gate_id,
            'reason': self.reason,
            'triggered_by': self.triggered_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
