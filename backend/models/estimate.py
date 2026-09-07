"""
FIXCONNECT - Repair Estimate Models
Supports parts + labor + ₹199 inspection fee calculation and customer approval/deferral.
"""

from datetime import datetime
from backend.extensions import db


class Estimate(db.Model):
    __tablename__ = 'estimates'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    booking_id = db.Column(db.String(20), db.ForeignKey('bookings.id', ondelete='CASCADE'), unique=True, nullable=False)
    inspection_id = db.Column(db.Integer, db.ForeignKey('inspections.id', ondelete='CASCADE'), nullable=False)
    parts_cost = db.Column(db.Numeric(10, 2), default=0.00, nullable=False)
    labor_cost = db.Column(db.Numeric(10, 2), default=0.00, nullable=False)
    inspection_fee = db.Column(db.Numeric(10, 2), default=199.00, nullable=False)  # ₹199 fee included
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    decision = db.Column(db.Enum('PENDING', 'APPROVED', 'DEFERRED', name='estimate_decisions'), default='PENDING', nullable=False)
    decision_notes = db.Column(db.Text)
    decision_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    items = db.relationship('EstimateItem', backref='estimate', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'booking_id': self.booking_id,
            'inspection_id': self.inspection_id,
            'parts_cost': float(self.parts_cost),
            'labor_cost': float(self.labor_cost),
            'inspection_fee': float(self.inspection_fee),
            'total_amount': float(self.total_amount),
            'decision': self.decision,
            'decision_notes': self.decision_notes,
            'decision_at': self.decision_at.isoformat() if self.decision_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'items': [item.to_dict() for item in self.items]
        }


class EstimateItem(db.Model):
    __tablename__ = 'estimate_items'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    estimate_id = db.Column(db.Integer, db.ForeignKey('estimates.id', ondelete='CASCADE'), nullable=False)
    item_type = db.Column(db.Enum('PART', 'LABOR', 'INSPECTION', name='estimate_item_types'), nullable=False)
    description = db.Column(db.String(255), nullable=False)
    quantity = db.Column(db.Integer, default=1, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    total_price = db.Column(db.Numeric(10, 2), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'estimate_id': self.estimate_id,
            'item_type': self.item_type,
            'description': self.description,
            'quantity': self.quantity,
            'unit_price': float(self.unit_price),
            'total_price': float(self.total_price)
        }
