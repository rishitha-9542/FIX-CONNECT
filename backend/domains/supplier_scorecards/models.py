"""
FIXCONNECT - Supplier Scorecards, Delivery Metrics & CAPA Governance ORM Models
"""

from datetime import datetime, timezone
from decimal import Decimal
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


SUPPLIER_TIERS = ('PREFERRED', 'APPROVED', 'PROBATION', 'BLACKLISTED')
RATING_GRADES = ('A_PLUS', 'A', 'B', 'C', 'FAIL')
CAPA_STATUSES = ('OPEN', 'SUBMITTED', 'VERIFIED_CLOSED', 'ESCALATED')


class SupplierProfile(db.Model):
    __tablename__ = 'sup_supplier_profiles'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    supplier_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    legal_name = db.Column(db.String(160), nullable=False, index=True)
    gstin = db.Column(db.String(15), unique=True, nullable=False, index=True)
    pan_number = db.Column(db.String(10), nullable=True, index=True)
    msme_udyam_ref = db.Column(db.String(32), nullable=True)
    kyc_verified = db.Column(db.Boolean, nullable=False, default=False, index=True)
    tier = db.Column(
        db.Enum(*SUPPLIER_TIERS, name='sup_supplier_tiers'),
        nullable=False,
        default='APPROVED',
        index=True,
    )
    blacklist_reason = db.Column(db.Text, nullable=True)
    credit_days = db.Column(db.Integer, nullable=False, default=30)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    metrics = db.relationship(
        'SupplierDeliveryMetric',
        backref='supplier',
        lazy=True,
        cascade='all, delete-orphan',
        order_by='SupplierDeliveryMetric.period_month.desc()',
    )
    capa_actions = db.relationship(
        'SupplierCAPAAction',
        backref='supplier',
        lazy=True,
        cascade='all, delete-orphan',
        order_by='SupplierCAPAAction.created_at.desc()',
    )

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'supplier_code': self.supplier_code,
            'legal_name': self.legal_name,
            'gstin': self.gstin,
            'pan_number': self.pan_number,
            'msme_udyam_ref': self.msme_udyam_ref,
            'kyc_verified': bool(self.kyc_verified),
            'tier': self.tier,
            'blacklist_reason': self.blacklist_reason,
            'credit_days': self.credit_days,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class SupplierDeliveryMetric(db.Model):
    __tablename__ = 'sup_delivery_metrics'
    __table_args__ = (
        db.UniqueConstraint('supplier_id', 'period_month', name='uq_sup_metric_supplier_period'),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    eval_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    supplier_id = db.Column(
        db.Integer,
        db.ForeignKey('sup_supplier_profiles.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    period_month = db.Column(db.String(7), nullable=False, index=True)
    total_orders = db.Column(db.Integer, nullable=False)
    on_time_orders = db.Column(db.Integer, nullable=False)
    units_supplied = db.Column(db.Integer, nullable=False)
    defective_units = db.Column(db.Integer, nullable=False)
    invoice_accuracy_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('100.00'))
    lead_time_avg_days = db.Column(db.Numeric(6, 2), nullable=False, default=Decimal('1.00'))
    otd_pct = db.Column(db.Numeric(5, 2), nullable=False)
    defect_ppm = db.Column(db.Numeric(12, 2), nullable=False)
    composite_score = db.Column(db.Numeric(5, 2), nullable=False)
    rating_grade = db.Column(
        db.Enum(*RATING_GRADES, name='sup_rating_grades'),
        nullable=False,
        index=True,
    )
    recorded_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'eval_ref': self.eval_ref,
            'supplier_id': self.supplier_id,
            'period_month': self.period_month,
            'total_orders': self.total_orders,
            'on_time_orders': self.on_time_orders,
            'units_supplied': self.units_supplied,
            'defective_units': self.defective_units,
            'invoice_accuracy_pct': float(self.invoice_accuracy_pct or 0),
            'lead_time_avg_days': float(self.lead_time_avg_days or 0),
            'otd_pct': float(self.otd_pct or 0),
            'defect_ppm': float(self.defect_ppm or 0),
            'composite_score': float(self.composite_score or 0),
            'rating_grade': self.rating_grade,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }


class SupplierCAPAAction(db.Model):
    __tablename__ = 'sup_capa_actions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    capa_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    supplier_id = db.Column(
        db.Integer,
        db.ForeignKey('sup_supplier_profiles.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    trigger_reason = db.Column(db.String(255), nullable=False)
    corrective_plan = db.Column(db.Text, nullable=True)
    target_date = db.Column(db.Date, nullable=False)
    status = db.Column(
        db.Enum(*CAPA_STATUSES, name='sup_capa_statuses'),
        nullable=False,
        default='OPEN',
        index=True,
    )
    issued_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
    )
    closed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'capa_ref': self.capa_ref,
            'supplier_id': self.supplier_id,
            'trigger_reason': self.trigger_reason,
            'corrective_plan': self.corrective_plan,
            'target_date': self.target_date.isoformat() if self.target_date else None,
            'status': self.status,
            'issued_by_user_id': self.issued_by_user_id,
            'closed_at': self.closed_at.isoformat() if self.closed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
