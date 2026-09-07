"""
FIXCONNECT - Reliability & 30-Day Warranty Repair Records
Dynamic reliability metrics, automatic governance thresholds, and warranty tracking.
"""

from datetime import datetime, timedelta
from backend.extensions import db


class Reliability(db.Model):
    __tablename__ = 'reliability'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    technician_id = db.Column(db.Integer, db.ForeignKey('technicians.id', ondelete='CASCADE'), unique=True, nullable=False)
    rating = db.Column(db.Numeric(3, 2), default=5.00, nullable=False)
    completed_jobs = db.Column(db.Integer, default=0, nullable=False)
    no_shows = db.Column(db.Integer, default=0, nullable=False)
    cancellations = db.Column(db.Integer, default=0, nullable=False)
    response_rate = db.Column(db.Numeric(5, 2), default=100.00, nullable=False)
    on_time_rate = db.Column(db.Numeric(5, 2), default=100.00, nullable=False)
    reliability_score = db.Column(db.Integer, default=95, nullable=False)
    warning_count = db.Column(db.Integer, default=0, nullable=False)
    is_suspended = db.Column(db.Boolean, default=False, nullable=False)
    last_evaluated_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'technician_id': self.technician_id,
            'rating': float(self.rating) if self.rating is not None else 5.0,
            'completed_jobs': self.completed_jobs,
            'no_shows': self.no_shows,
            'cancellations': self.cancellations,
            'response_rate': float(self.response_rate) if self.response_rate is not None else 100.0,
            'on_time_rate': float(self.on_time_rate) if self.on_time_rate is not None else 100.0,
            'reliability_score': self.reliability_score,
            'warning_count': self.warning_count,
            'is_suspended': self.is_suspended,
            'last_evaluated_at': self.last_evaluated_at.isoformat() if self.last_evaluated_at else None
        }


class RepairRecord(db.Model):
    __tablename__ = 'repair_records'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    booking_id = db.Column(db.String(20), db.ForeignKey('bookings.id', ondelete='RESTRICT'), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='RESTRICT'), nullable=False)
    technician_id = db.Column(db.Integer, db.ForeignKey('technicians.id', ondelete='RESTRICT'), nullable=False)
    device_category = db.Column(db.String(100), nullable=False)
    device_model = db.Column(db.String(100))
    problem_fixed = db.Column(db.Text, nullable=False)
    parts_replaced = db.Column(db.Text)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    warranty_valid_until = db.Column(db.Date, nullable=False)  # completed_at + 30 days
    is_repeat_reported = db.Column(db.Boolean, default=False, nullable=False)

    # Relationships
    customer = db.relationship('Customer', backref='repair_records')
    technician = db.relationship('Technician', backref='repair_records')

    def to_dict(self):
        return {
            'id': self.id,
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'technician_id': self.technician_id,
            'technician_name': self.technician.name if hasattr(self, 'technician') and self.technician else None,
            'device_category': self.device_category,
            'device_model': self.device_model,
            'problem_fixed': self.problem_fixed,
            'parts_replaced': self.parts_replaced,
            'total_amount': float(self.total_amount),
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'warranty_valid_until': self.warranty_valid_until.isoformat() if self.warranty_valid_until else None,
            'is_repeat_reported': self.is_repeat_reported
        }
