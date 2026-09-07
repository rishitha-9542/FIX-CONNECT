"""
FIXCONNECT - Booking & Workflow State Machine Models
Strict Rule: Booking Payment = ₹0. 10-stage sequential state machine.
"""

from datetime import datetime
from backend.extensions import db


class Booking(db.Model):
    __tablename__ = 'bookings'

    id = db.Column(db.String(20), primary_key=True)  # e.g. BK-1001
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='RESTRICT'), nullable=False)
    technician_id = db.Column(db.Integer, db.ForeignKey('technicians.id', ondelete='RESTRICT'), nullable=False)
    device_category = db.Column(db.String(100), nullable=False)
    device_brand = db.Column(db.String(100))
    device_model = db.Column(db.String(100))
    problem_description = db.Column(db.Text, nullable=False)
    booking_date = db.Column(db.Date, nullable=False)
    time_slot = db.Column(db.Enum('MORNING', 'AFTERNOON', 'EVENING', name='booking_time_slots'), nullable=False)
    customer_address = db.Column(db.Text, nullable=False)
    customer_area = db.Column(db.String(100), nullable=False)
    customer_pincode = db.Column(db.String(10), nullable=False)
    customer_lat = db.Column(db.Numeric(10, 8), nullable=False)
    customer_lon = db.Column(db.Numeric(11, 8), nullable=False)
    booking_fee = db.Column(db.Numeric(10, 2), default=0.00, nullable=False)  # STRICT: 0.00
    status = db.Column(db.Enum(
        'BOOKED',
        'ACCEPTED',
        'ON_THE_WAY',
        'ARRIVED',
        'INSPECTION_STARTED',
        'INSPECTION_COMPLETED',
        'ESTIMATE_GIVEN',
        'WAITING_FOR_APPROVAL',
        'REPAIR_APPROVED',
        'REPAIR_IN_PROGRESS',
        'COMPLETED',
        'CUSTOMER_DEFERRED',
        'REPAIR_DEFERRED',
        'CANCELLED',
        name='booking_statuses'
    ), default='BOOKED', nullable=False, index=True)
    cancellation_reason = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    status_history = db.relationship('BookingStatusHistory', backref='booking', lazy='dynamic', cascade='all, delete-orphan')
    inspection = db.relationship('Inspection', backref='booking', uselist=False, cascade='all, delete-orphan')
    estimate = db.relationship('Estimate', backref='booking', uselist=False, cascade='all, delete-orphan')
    payments = db.relationship('Payment', backref='booking', lazy='dynamic')
    review = db.relationship('Review', backref='booking', uselist=False, cascade='all, delete-orphan')
    complaints = db.relationship('Complaint', backref='booking', lazy='dynamic')

    @property
    def inspection_fee(self):
        if self.technician and hasattr(self.technician, 'inspection_fee') and self.technician.inspection_fee is not None:
            return float(self.technician.inspection_fee)
        return 199.0

    def to_dict(self):
        return {
            'id': self.id,
            'customer_id': self.customer_id,
            'customer_name': self.customer.name if self.customer else None,
            'customer_phone': self.customer.user.phone if self.customer and self.customer.user else None,
            'technician_id': self.technician_id,
            'technician_name': self.technician.name if self.technician else None,
            'technician_phone': self.technician.user.phone if self.technician and self.technician.user else None,
            'device_category': self.device_category,
            'device_brand': self.device_brand,
            'device_model': self.device_model,
            'problem_description': self.problem_description,
            'booking_date': self.booking_date.isoformat() if self.booking_date else None,
            'time_slot': self.time_slot,
            'customer_address': self.customer_address,
            'customer_area': self.customer_area,
            'customer_pincode': self.customer_pincode,
            'customer_lat': float(self.customer_lat) if self.customer_lat is not None else 16.5062,
            'customer_lon': float(self.customer_lon) if self.customer_lon is not None else 80.6480,
            'booking_fee': float(self.booking_fee),
            'status': self.status,
            'cancellation_reason': self.cancellation_reason,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class BookingStatusHistory(db.Model):
    __tablename__ = 'booking_status_history'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    booking_id = db.Column(db.String(20), db.ForeignKey('bookings.id', ondelete='CASCADE'), nullable=False, index=True)
    from_status = db.Column(db.String(50))
    to_status = db.Column(db.String(50), nullable=False)
    changed_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'booking_id': self.booking_id,
            'from_status': self.from_status,
            'to_status': self.to_status,
            'changed_by_user_id': self.changed_by_user_id,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
