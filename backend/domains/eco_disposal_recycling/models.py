"""
FIXCONNECT - Eco Disposal & Recycling ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class EwastePickupRequest(db.Model):
    __tablename__ = 'eco_pickup_requests'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    pickup_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    appliance_category = db.Column(db.String(32), nullable=False)
    estimated_weight_kg = db.Column(db.Float, nullable=False)
    pickup_status = db.Column(db.String(24), nullable=False, default='SCHEDULED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'pickup_ref': self.pickup_ref,
            'customer_id': self.customer_id,
            'appliance_category': self.appliance_category,
            'estimated_weight_kg': round(float(self.estimated_weight_kg), 2),
            'pickup_status': self.pickup_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class AuthorizedRecyclerManifest(db.Model):
    __tablename__ = 'eco_recycler_manifests'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    manifest_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    pickup_id = db.Column(
        db.Integer,
        db.ForeignKey('eco_pickup_requests.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    recycler_code = db.Column(db.String(40), nullable=False)
    actual_weight_kg = db.Column(db.Float, nullable=False)
    certificate_url = db.Column(db.String(200), nullable=False)
    dispatched_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'manifest_ref': self.manifest_ref,
            'pickup_id': self.pickup_id,
            'recycler_code': self.recycler_code,
            'actual_weight_kg': round(float(self.actual_weight_kg), 2),
            'certificate_url': self.certificate_url,
            'dispatched_at': self.dispatched_at.isoformat() if self.dispatched_at else None,
        }


class GreenCreditReward(db.Model):
    __tablename__ = 'eco_green_credits'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    credit_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    pickup_id = db.Column(
        db.Integer,
        db.ForeignKey('eco_pickup_requests.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    credits_inr = db.Column(db.Float, nullable=False)
    redeemed = db.Column(db.Boolean, nullable=False, default=False)
    issued_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'credit_ref': self.credit_ref,
            'pickup_id': self.pickup_id,
            'customer_id': self.customer_id,
            'credits_inr': round(float(self.credits_inr), 2),
            'redeemed': bool(self.redeemed),
            'issued_at': self.issued_at.isoformat() if self.issued_at else None,
        }


class EcoComplianceCertificate(db.Model):
    __tablename__ = 'eco_compliance_certs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    cert_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    manifest_id = db.Column(
        db.Integer,
        db.ForeignKey('eco_recycler_manifests.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    cpcb_form_code = db.Column(db.String(32), nullable=False)
    verified = db.Column(db.Boolean, nullable=False, default=True)
    issued_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'cert_ref': self.cert_ref,
            'manifest_id': self.manifest_id,
            'cpcb_form_code': self.cpcb_form_code,
            'verified': bool(self.verified),
            'issued_at': self.issued_at.isoformat() if self.issued_at else None,
        }
