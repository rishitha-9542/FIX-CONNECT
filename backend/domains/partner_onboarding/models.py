"""
FIXCONNECT - Partner Onboarding ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class PartnerApplication(db.Model):
    __tablename__ = 'pob_applications'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    application_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    applicant_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False, index=True)
    city_code = db.Column(db.String(24), nullable=False, index=True)
    primary_trade = db.Column(db.String(48), nullable=False)
    experience_years = db.Column(db.Integer, nullable=False, default=1)
    stage = db.Column(db.String(24), nullable=False, default='APPLIED', index=True)
    readiness_score = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'application_ref': self.application_ref,
            'applicant_name': self.applicant_name,
            'phone': self.phone,
            'city_code': self.city_code,
            'primary_trade': self.primary_trade,
            'experience_years': self.experience_years,
            'stage': self.stage,
            'readiness_score': round(float(self.readiness_score), 1),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class PartnerKycDocument(db.Model):
    __tablename__ = 'pob_kyc_documents'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    doc_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    application_id = db.Column(
        db.Integer,
        db.ForeignKey('pob_applications.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    doc_type = db.Column(db.String(32), nullable=False)
    masked_number = db.Column(db.String(48), nullable=False)
    verification_status = db.Column(db.String(24), nullable=False, default='PENDING', index=True)
    reviewer_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'doc_ref': self.doc_ref,
            'application_id': self.application_id,
            'doc_type': self.doc_type,
            'masked_number': self.masked_number,
            'verification_status': self.verification_status,
            'reviewer_id': self.reviewer_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class PartnerBackgroundCheck(db.Model):
    __tablename__ = 'pob_bgv_checks'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    bgv_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    application_id = db.Column(
        db.Integer,
        db.ForeignKey('pob_applications.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    agency_name = db.Column(db.String(80), nullable=False)
    police_clearance_ok = db.Column(db.Boolean, nullable=False, default=False)
    address_verified_ok = db.Column(db.Boolean, nullable=False, default=False)
    result = db.Column(db.String(24), nullable=False, default='PENDING', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'bgv_ref': self.bgv_ref,
            'application_id': self.application_id,
            'agency_name': self.agency_name,
            'police_clearance_ok': bool(self.police_clearance_ok),
            'address_verified_ok': bool(self.address_verified_ok),
            'result': self.result,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class StarterKitAssignment(db.Model):
    __tablename__ = 'pob_kit_assignments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    kit_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    application_id = db.Column(
        db.Integer,
        db.ForeignKey('pob_applications.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    kit_sku = db.Column(db.String(40), nullable=False)
    uniform_size = db.Column(db.String(8), nullable=False, default='L')
    security_deposit_inr = db.Column(db.Float, nullable=False, default=1500.0)
    dispatched = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'kit_ref': self.kit_ref,
            'application_id': self.application_id,
            'kit_sku': self.kit_sku,
            'uniform_size': self.uniform_size,
            'security_deposit_inr': round(float(self.security_deposit_inr), 2),
            'dispatched': bool(self.dispatched),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
