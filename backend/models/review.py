"""
FIXCONNECT - Customer & Technician Review Model
Multi-criteria 5-star ratings: quality, behavior, timeliness, comment.
"""

from datetime import datetime
from backend.extensions import db


class Review(db.Model):
    __tablename__ = 'reviews'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    booking_id = db.Column(db.String(20), db.ForeignKey('bookings.id', ondelete='CASCADE'), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='RESTRICT'), nullable=False)
    technician_id = db.Column(db.Integer, db.ForeignKey('technicians.id', ondelete='RESTRICT'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    service_quality = db.Column(db.Integer, nullable=False)
    behavior = db.Column(db.Integer, nullable=False)
    timeliness = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text)
    technician_rating_of_customer = db.Column(db.Integer)
    technician_comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'customer_name': self.customer.name if hasattr(self, 'customer') and self.customer else None,
            'technician_id': self.technician_id,
            'technician_name': self.technician.name if hasattr(self, 'technician') and self.technician else None,
            'rating': self.rating,
            'service_quality': self.service_quality,
            'behavior': self.behavior,
            'timeliness': self.timeliness,
            'comment': self.comment,
            'technician_rating_of_customer': self.technician_rating_of_customer,
            'technician_comment': self.technician_comment,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
