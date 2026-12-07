"""
FIXCONNECT - Skill Certification & Licensing ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class CertificationTrack(db.Model):
    __tablename__ = 'sc_cert_tracks'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    track_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    device_category = db.Column(db.String(64), nullable=False, index=True)
    safety_tier = db.Column(db.String(24), nullable=False, default='HIGH_VOLTAGE')
    validity_months = db.Column(db.Integer, nullable=False, default=12)
    min_practical_score = db.Column(db.Integer, nullable=False, default=80)
    requires_mentor_signoff = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'track_code': self.track_code,
            'device_category': self.device_category,
            'safety_tier': self.safety_tier,
            'validity_months': self.validity_months,
            'min_practical_score': self.min_practical_score,
            'requires_mentor_signoff': bool(self.requires_mentor_signoff),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class TechnicianSkillLicense(db.Model):
    __tablename__ = 'sc_tech_licenses'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    license_number = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    track_id = db.Column(db.Integer, db.ForeignKey('sc_cert_tracks.id', ondelete='CASCADE'), nullable=False, index=True)
    practical_score = db.Column(db.Integer, nullable=False)
    issued_date = db.Column(db.String(10), nullable=False)
    expires_date = db.Column(db.String(10), nullable=False, index=True)
    status = db.Column(db.String(24), nullable=False, default='ACTIVE', index=True)  # ACTIVE, EXPIRING_SOON, EXPIRED, REVOKED
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'license_number': self.license_number,
            'technician_id': self.technician_id,
            'track_id': self.track_id,
            'practical_score': self.practical_score,
            'issued_date': self.issued_date,
            'expires_date': self.expires_date,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class MentorRideAlongAssessment(db.Model):
    __tablename__ = 'sc_mentor_assessments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    assessment_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    mentor_technician_id = db.Column(db.Integer, nullable=False)
    track_id = db.Column(db.Integer, db.ForeignKey('sc_cert_tracks.id', ondelete='CASCADE'), nullable=False)
    safety_score = db.Column(db.Integer, nullable=False)
    diagnostics_score = db.Column(db.Integer, nullable=False)
    customer_comms_score = db.Column(db.Integer, nullable=False)
    composite_score = db.Column(db.Float, nullable=False)
    passed = db.Column(db.Boolean, nullable=False, default=False)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'assessment_ref': self.assessment_ref,
            'technician_id': self.technician_id,
            'mentor_technician_id': self.mentor_technician_id,
            'track_id': self.track_id,
            'safety_score': self.safety_score,
            'diagnostics_score': self.diagnostics_score,
            'customer_comms_score': self.customer_comms_score,
            'composite_score': round(float(self.composite_score), 1),
            'passed': bool(self.passed),
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class DispatchEligibilityCheckLog(db.Model):
    __tablename__ = 'sc_eligibility_checks'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    check_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    device_category = db.Column(db.String(64), nullable=False)
    eligible = db.Column(db.Boolean, nullable=False)
    reason = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'check_ref': self.check_ref,
            'technician_id': self.technician_id,
            'device_category': self.device_category,
            'eligible': bool(self.eligible),
            'reason': self.reason,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
