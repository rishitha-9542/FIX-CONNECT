"""
FIXCONNECT - Parts Authenticity & Refrigerant Compliance ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class OemPartAuthenticitySeal(db.Model):
    __tablename__ = 'pw_authenticity_seals'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    seal_code = db.Column(db.String(48), nullable=False, unique=True, index=True)
    part_sku = db.Column(db.String(64), nullable=False, index=True)
    manufacturer = db.Column(db.String(80), nullable=False)
    batch_code = db.Column(db.String(40), nullable=False, index=True)
    serial_number = db.Column(db.String(64), nullable=False, unique=True, index=True)
    hmac_signature = db.Column(db.String(64), nullable=False)
    oem_warranty_months = db.Column(db.Integer, nullable=False, default=12)
    verification_count = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(24), nullable=False, default='AUTHENTIC', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'seal_code': self.seal_code,
            'part_sku': self.part_sku,
            'manufacturer': self.manufacturer,
            'batch_code': self.batch_code,
            'serial_number': self.serial_number,
            'hmac_signature': self.hmac_signature,
            'oem_warranty_months': self.oem_warranty_months,
            'verification_count': self.verification_count,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ManufacturerRecallCampaign(db.Model):
    __tablename__ = 'pw_recall_campaigns'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    campaign_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    manufacturer = db.Column(db.String(80), nullable=False)
    part_sku = db.Column(db.String(64), nullable=False, index=True)
    batch_code = db.Column(db.String(40), nullable=False, index=True)
    defect_reason = db.Column(db.Text, nullable=False)
    safety_severity = db.Column(db.String(20), nullable=False, default='HIGH')
    affected_units_flagged = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(24), nullable=False, default='ACTIVE', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'campaign_ref': self.campaign_ref,
            'manufacturer': self.manufacturer,
            'part_sku': self.part_sku,
            'batch_code': self.batch_code,
            'defect_reason': self.defect_reason,
            'safety_severity': self.safety_severity,
            'affected_units_flagged': self.affected_units_flagged,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class RefrigerantCylTracking(db.Model):
    __tablename__ = 'pw_refrigerant_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    log_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    booking_id = db.Column(db.String(32), nullable=False, index=True)
    cylinder_serial = db.Column(db.String(48), nullable=False)
    refrigerant_type = db.Column(db.String(16), nullable=False)  # R32, R410A, R134A, R600A
    weight_issued_grams = db.Column(db.Float, nullable=False)
    weight_charged_grams = db.Column(db.Float, nullable=False)
    weight_recovered_grams = db.Column(db.Float, nullable=False, default=0.0)
    unaccounted_loss_grams = db.Column(db.Float, nullable=False, default=0.0)
    compliance_status = db.Column(db.String(24), nullable=False, default='COMPLIANT', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'log_ref': self.log_ref,
            'technician_id': self.technician_id,
            'booking_id': self.booking_id,
            'cylinder_serial': self.cylinder_serial,
            'refrigerant_type': self.refrigerant_type,
            'weight_issued_grams': round(float(self.weight_issued_grams), 1),
            'weight_charged_grams': round(float(self.weight_charged_grams), 1),
            'weight_recovered_grams': round(float(self.weight_recovered_grams), 1),
            'unaccounted_loss_grams': round(float(self.unaccounted_loss_grams), 1),
            'compliance_status': self.compliance_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class PartRecallClaim(db.Model):
    __tablename__ = 'pw_recall_claims'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    claim_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey('pw_recall_campaigns.id', ondelete='CASCADE'), nullable=False, index=True)
    seal_id = db.Column(db.Integer, db.ForeignKey('pw_authenticity_seals.id', ondelete='CASCADE'), nullable=False, index=True)
    replacement_cost_inr = db.Column(db.Numeric(10, 2), nullable=False)
    labor_allowance_inr = db.Column(db.Numeric(10, 2), nullable=False, default=350.0)
    total_recovery_inr = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='SUBMITTED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'claim_ref': self.claim_ref,
            'campaign_id': self.campaign_id,
            'seal_id': self.seal_id,
            'replacement_cost_inr': float(self.replacement_cost_inr or 0.0),
            'labor_allowance_inr': float(self.labor_allowance_inr or 0.0),
            'total_recovery_inr': float(self.total_recovery_inr or 0.0),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
