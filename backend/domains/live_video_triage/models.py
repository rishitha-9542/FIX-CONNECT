"""
FIXCONNECT - Live Video Triage ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class VideoTriageSession(db.Model):
    __tablename__ = 'lvt_triage_sessions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    session_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    appliance_type = db.Column(db.String(32), nullable=False, index=True)
    symptom_summary = db.Column(db.String(280), nullable=False)
    media_stream_token = db.Column(db.String(80), nullable=False)
    booking_fee_inr = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(24), nullable=False, default='QUEUED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'session_ref': self.session_ref,
            'customer_id': self.customer_id,
            'appliance_type': self.appliance_type,
            'symptom_summary': self.symptom_summary,
            'media_stream_token': self.media_stream_token,
            'booking_fee_inr': round(float(self.booking_fee_inr), 2),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class TriageDiagnosticFinding(db.Model):
    __tablename__ = 'lvt_diagnostic_findings'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    finding_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    session_id = db.Column(
        db.Integer,
        db.ForeignKey('lvt_triage_sessions.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    probable_fault_code = db.Column(db.String(32), nullable=False)
    verdict = db.Column(db.String(32), nullable=False, index=True)
    inspection_cap_inr = db.Column(db.Float, nullable=False, default=199.0)
    notes = db.Column(db.String(255), nullable=True)
    assessed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'finding_ref': self.finding_ref,
            'session_id': self.session_id,
            'technician_id': self.technician_id,
            'probable_fault_code': self.probable_fault_code,
            'verdict': self.verdict,
            'inspection_cap_inr': round(float(self.inspection_cap_inr), 2),
            'notes': self.notes,
            'assessed_at': self.assessed_at.isoformat() if self.assessed_at else None,
        }


class TriagePreStageOrder(db.Model):
    __tablename__ = 'lvt_part_prestages'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    prestage_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    session_id = db.Column(
        db.Integer,
        db.ForeignKey('lvt_triage_sessions.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    sku_code = db.Column(db.String(40), nullable=False, index=True)
    qty_reserved = db.Column(db.Integer, nullable=False, default=1)
    unit_price_inr = db.Column(db.Float, nullable=False, default=0.0)
    hub_code = db.Column(db.String(24), nullable=False, default='BLR-CENTRAL')
    status = db.Column(db.String(24), nullable=False, default='STAGED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'prestage_ref': self.prestage_ref,
            'session_id': self.session_id,
            'sku_code': self.sku_code,
            'qty_reserved': self.qty_reserved,
            'unit_price_inr': round(float(self.unit_price_inr), 2),
            'hub_code': self.hub_code,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class TriageOutcomeMetric(db.Model):
    __tablename__ = 'lvt_outcome_metrics'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    metric_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    session_id = db.Column(
        db.Integer,
        db.ForeignKey('lvt_triage_sessions.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    first_visit_fixed = db.Column(db.Boolean, nullable=False, default=True)
    visit_avoided = db.Column(db.Boolean, nullable=False, default=False)
    customer_rating = db.Column(db.Integer, nullable=False, default=5)
    recorded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'metric_ref': self.metric_ref,
            'session_id': self.session_id,
            'first_visit_fixed': bool(self.first_visit_fixed),
            'visit_avoided': bool(self.visit_avoided),
            'customer_rating': self.customer_rating,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }
