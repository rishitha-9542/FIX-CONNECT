"""
FIXCONNECT - Diagnostic Knowledge ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class ApplianceSymptom(db.Model):
    __tablename__ = 'dkg_symptom_codes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    symptom_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    device_category = db.Column(db.String(48), nullable=False, index=True)
    symptom_title = db.Column(db.String(120), nullable=False)
    severity_hint = db.Column(db.String(16), nullable=False, default='MEDIUM')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'symptom_code': self.symptom_code,
            'device_category': self.device_category,
            'symptom_title': self.symptom_title,
            'severity_hint': self.severity_hint,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class FaultDiagnosisNode(db.Model):
    __tablename__ = 'dkg_fault_hypotheses'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    fault_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    symptom_id = db.Column(
        db.Integer,
        db.ForeignKey('dkg_symptom_codes.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    root_cause = db.Column(db.String(160), nullable=False)
    recommended_part_sku = db.Column(db.String(40), nullable=False)
    estimated_labor_mins = db.Column(db.Integer, nullable=False, default=45)
    confidence_prior = db.Column(db.Float, nullable=False, default=0.75)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'fault_code': self.fault_code,
            'symptom_id': self.symptom_id,
            'root_cause': self.root_cause,
            'recommended_part_sku': self.recommended_part_sku,
            'estimated_labor_mins': self.estimated_labor_mins,
            'confidence_prior': round(float(self.confidence_prior), 3),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class DiagnosticOutcomeLog(db.Model):
    __tablename__ = 'dkg_field_outcomes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    outcome_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    booking_id = db.Column(db.Integer, nullable=False, index=True)
    fault_node_id = db.Column(
        db.Integer,
        db.ForeignKey('dkg_fault_hypotheses.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    actual_part_used = db.Column(db.String(40), nullable=False)
    first_time_fix = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'outcome_ref': self.outcome_ref,
            'booking_id': self.booking_id,
            'fault_node_id': self.fault_node_id,
            'actual_part_used': self.actual_part_used,
            'first_time_fix': bool(self.first_time_fix),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class DiagnosticRepairTip(db.Model):
    __tablename__ = 'dkg_troubleshooting_tips'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tip_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    device_category = db.Column(db.String(48), nullable=False, index=True)
    tip_title = db.Column(db.String(120), nullable=False)
    safety_precaution = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'tip_ref': self.tip_ref,
            'device_category': self.device_category,
            'tip_title': self.tip_title,
            'safety_precaution': self.safety_precaution,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
