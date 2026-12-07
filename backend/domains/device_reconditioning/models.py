"""
FIXCONNECT - Device Reconditioning ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class RefurbishIntakeUnit(db.Model):
    __tablename__ = 'drc_intake_units'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    unit_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    device_category = db.Column(db.String(48), nullable=False, index=True)
    brand_model = db.Column(db.String(100), nullable=False)
    serial_number = db.Column(db.String(64), nullable=False, unique=True, index=True)
    acquisition_cost_inr = db.Column(db.Float, nullable=False)
    stage = db.Column(db.String(24), nullable=False, default='INTAKE', index=True)
    grade = db.Column(db.String(16), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'unit_ref': self.unit_ref,
            'device_category': self.device_category,
            'brand_model': self.brand_model,
            'serial_number': self.serial_number,
            'acquisition_cost_inr': round(float(self.acquisition_cost_inr), 2),
            'stage': self.stage,
            'grade': self.grade,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class RefurbishWorkOrder(db.Model):
    __tablename__ = 'drc_work_orders'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    order_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    unit_id = db.Column(
        db.Integer,
        db.ForeignKey('drc_intake_units.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    parts_cost_inr = db.Column(db.Float, nullable=False, default=0.0)
    labor_cost_inr = db.Column(db.Float, nullable=False, default=0.0)
    completed = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'order_ref': self.order_ref,
            'unit_id': self.unit_id,
            'technician_id': self.technician_id,
            'parts_cost_inr': round(float(self.parts_cost_inr), 2),
            'labor_cost_inr': round(float(self.labor_cost_inr), 2),
            'completed': bool(self.completed),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class RefurbishQcCertificate(db.Model):
    __tablename__ = 'drc_qc_certificates'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    cert_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    unit_id = db.Column(
        db.Integer,
        db.ForeignKey('drc_intake_units.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    electrical_safety_ok = db.Column(db.Boolean, nullable=False)
    cosmetic_score = db.Column(db.Integer, nullable=False)
    assigned_grade = db.Column(db.String(16), nullable=False)
    warranty_months = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'cert_ref': self.cert_ref,
            'unit_id': self.unit_id,
            'electrical_safety_ok': bool(self.electrical_safety_ok),
            'cosmetic_score': self.cosmetic_score,
            'assigned_grade': self.assigned_grade,
            'warranty_months': self.warranty_months,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class RefurbishResaleListing(db.Model):
    __tablename__ = 'drc_resale_listings'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    listing_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    unit_id = db.Column(
        db.Integer,
        db.ForeignKey('drc_intake_units.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    suggested_price_inr = db.Column(db.Float, nullable=False)
    margin_pct = db.Column(db.Float, nullable=False)
    is_published = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'listing_ref': self.listing_ref,
            'unit_id': self.unit_id,
            'suggested_price_inr': round(float(self.suggested_price_inr), 2),
            'margin_pct': round(float(self.margin_pct), 2),
            'is_published': bool(self.is_published),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
