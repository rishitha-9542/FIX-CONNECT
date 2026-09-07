"""
FIXCONNECT - Doorstep Inspection Model
Captures diagnostic findings, root cause, and standard ₹199 inspection fee.
"""

from datetime import datetime
from backend.extensions import db


class Inspection(db.Model):
    __tablename__ = 'inspections'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    booking_id = db.Column(db.String(20), db.ForeignKey('bookings.id', ondelete='CASCADE'), unique=True, nullable=False)
    technician_id = db.Column(db.Integer, db.ForeignKey('technicians.id', ondelete='RESTRICT'), nullable=False)
    diagnosed_problem = db.Column(db.Text, nullable=False)
    root_cause = db.Column(db.Text, nullable=False)
    required_parts = db.Column(db.Text)
    labor_details = db.Column(db.Text)
    inspection_fee = db.Column(db.Numeric(10, 2), default=199.00, nullable=False)  # Standard ₹199 fee
    notes = db.Column(db.Text)
    inspection_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    status = db.Column(db.Enum('PENDING', 'COMPLETED', name='inspection_status'), default='COMPLETED', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'booking_id': self.booking_id,
            'technician_id': self.technician_id,
            'technician_name': self.technician.name if hasattr(self, 'technician') and self.technician else None,
            'diagnosed_problem': self.diagnosed_problem,
            'root_cause': self.root_cause,
            'required_parts': self.required_parts,
            'labor_details': self.labor_details,
            'inspection_fee': float(self.inspection_fee),
            'notes': self.notes,
            'status': self.status,
            'inspection_date': self.inspection_date.isoformat() if self.inspection_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
