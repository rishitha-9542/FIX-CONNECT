"""
FIXCONNECT - 30-Day Post-Service Warranty Claim ORM Model
Persists customer warranty claims and zero-fee revisit authorizations.
"""

from datetime import datetime, timezone
from backend.extensions import db


class WarrantyClaim(db.Model):
    __tablename__ = 'warranty_claims'

    id = db.Column(db.String(32), primary_key=True)
    original_booking_id = db.Column(db.String(20), nullable=False, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    symptom = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False, default='')
    claim_date = db.Column(db.String(64), nullable=False)
    days_since_repair = db.Column(db.Integer, nullable=False, default=0)
    is_covered = db.Column(db.Boolean, nullable=False, default=True)
    status = db.Column(db.String(30), nullable=False, default='APPROVED_ZERO_FEE', index=True)
    revisit_booking_id = db.Column(db.String(32), nullable=True)
    inspection_fee_charged = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    labor_fee_charged = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self) -> dict:
        return {
            'claim_id': self.id,
            'original_booking_id': self.original_booking_id,
            'customer_id': self.customer_id,
            'technician_id': self.technician_id,
            'symptom': self.symptom,
            'description': self.description,
            'claim_date': self.claim_date,
            'days_since_repair': self.days_since_repair,
            'is_covered': bool(self.is_covered),
            'status': self.status,
            'revisit_booking_id': self.revisit_booking_id,
            'inspection_fee_charged': float(self.inspection_fee_charged or 0.0),
            'labor_fee_charged': float(self.labor_fee_charged or 0.0),
        }
