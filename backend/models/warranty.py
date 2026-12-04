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


class WarrantyCertificate(db.Model):
    """Persisted post-repair 30-day warranty certificate with verification digest."""

    __tablename__ = 'warranty_certificates'

    id = db.Column(db.String(32), primary_key=True)  # e.g. WARCERT-202612-XXXX
    booking_id = db.Column(db.String(20), unique=True, nullable=False, index=True)
    repair_record_id = db.Column(db.Integer, nullable=True, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    technician_id = db.Column(db.Integer, nullable=True, index=True)
    device_category = db.Column(db.String(100), nullable=False, default='Appliance')
    work_summary = db.Column(db.Text, nullable=False, default='')
    parts_covered = db.Column(db.Text, nullable=False, default='Standard service parts')
    coverage_days = db.Column(db.Integer, nullable=False, default=30)
    status = db.Column(db.String(20), nullable=False, default='ACTIVE', index=True)
    claim_count = db.Column(db.Integer, nullable=False, default=0)
    certificate_hash = db.Column(db.String(64), nullable=False)
    issued_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)

    def to_dict(self) -> dict:
        now = datetime.now(timezone.utc)
        exp = self.expires_at
        if exp and exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        days_remaining = max(0, (exp - now).days) if exp else 0
        return {
            'certificate_id': self.id,
            'booking_id': self.booking_id,
            'repair_record_id': self.repair_record_id,
            'customer_id': self.customer_id,
            'technician_id': self.technician_id,
            'device_category': self.device_category,
            'work_summary': self.work_summary,
            'parts_covered': self.parts_covered,
            'coverage_days': self.coverage_days,
            'status': 'EXPIRED' if (exp and now > exp and self.status == 'ACTIVE') else self.status,
            'claim_count': self.claim_count,
            'days_remaining': days_remaining,
            'certificate_hash': self.certificate_hash,
            'issued_at': self.issued_at.isoformat() if self.issued_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
        }


class WarrantyClaimEvent(db.Model):
    """Audit event log for warranty claim inspection and zero-fee revisit fulfillment."""

    __tablename__ = 'warranty_claim_events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    claim_id = db.Column(db.String(32), nullable=False, index=True)
    event_type = db.Column(db.String(40), nullable=False)
    notes = db.Column(db.Text, nullable=False, default='')
    actor_user_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'claim_id': self.claim_id,
            'event_type': self.event_type,
            'notes': self.notes,
            'actor_user_id': self.actor_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
