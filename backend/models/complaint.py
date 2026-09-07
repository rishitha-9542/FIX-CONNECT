"""
FIXCONNECT - Complaint & Dispute Resolution Models
Covers 8 dispute categories, investigation history, and 30-day warranty claims.
"""

from datetime import datetime
from backend.extensions import db


class Complaint(db.Model):
    __tablename__ = 'complaints'

    id = db.Column(db.String(20), primary_key=True)  # e.g. CMP-501
    booking_id = db.Column(db.String(20), db.ForeignKey('bookings.id', ondelete='RESTRICT'), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='RESTRICT'), nullable=False)
    technician_id = db.Column(db.Integer, db.ForeignKey('technicians.id', ondelete='RESTRICT'), nullable=False)
    category = db.Column(db.Enum(
        'TECHNICIAN_NO_SHOW',
        'WRONG_ESTIMATE',
        'POOR_REPAIR',
        'FALSE_COMPLETION',
        'OVERCHARGING',
        'UNPROFESSIONAL_BEHAVIOR',
        'SAME_PROBLEM_RETURNED',
        'OTHER',
        name='complaint_categories'
    ), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    is_warranty_claim = db.Column(db.Boolean, default=False, nullable=False)
    previous_repair_id = db.Column(db.Integer)
    status = db.Column(db.Enum('OPEN', 'INVESTIGATING', 'RESOLVED', 'ESCALATED', name='complaint_statuses'), default='OPEN', nullable=False, index=True)
    resolution_notes = db.Column(db.Text)
    resolved_by = db.Column(db.Integer, db.ForeignKey('admins.id', ondelete='SET NULL'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    resolved_at = db.Column(db.DateTime)

    # Relationships
    updates = db.relationship('ComplaintUpdate', backref='complaint', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'customer_name': self.customer.name if hasattr(self, 'customer') and self.customer else None,
            'technician_id': self.technician_id,
            'technician_name': self.technician.name if hasattr(self, 'technician') and self.technician else None,
            'category': self.category,
            'description': self.description,
            'is_warranty_claim': self.is_warranty_claim,
            'previous_repair_id': self.previous_repair_id,
            'status': self.status,
            'resolution_notes': self.resolution_notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'updates': [u.to_dict() for u in self.updates]
        }


class ComplaintUpdate(db.Model):
    __tablename__ = 'complaint_updates'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    complaint_id = db.Column(db.String(20), db.ForeignKey('complaints.id', ondelete='CASCADE'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status_change = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'complaint_id': self.complaint_id,
            'user_id': self.user_id,
            'user_email': self.user.email if hasattr(self, 'user') and self.user else None,
            'message': self.message,
            'status_change': self.status_change,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
