"""
FIXCONNECT - Quality Operations ORM Models
Persists QA checklist templates, quantitative inspection runs, CAPA rework orders,
and technician quality holds triggered by repeat defects.
"""

from datetime import datetime, timezone
import json
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


CAPA_STATUSES = (
    'OPEN',
    'ROOT_CAUSE_ASSIGNED',
    'REWORK_IN_PROGRESS',
    'RE_INSPECT_PENDING',
    'VERIFIED_CLOSED',
    'ESCALATED',
)
CAPA_SEVERITIES = ('MINOR', 'MAJOR', 'CRITICAL_SAFETY')
HOLD_STATUSES = ('ACTIVE_HOLD', 'RETRAINING_REQUIRED', 'REINSTATED')


def _safe_json(raw: str | None, default):
    if not raw:
        return default
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return default


class QAAuditTemplate(db.Model):
    __tablename__ = 'qa_audit_templates'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    template_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    device_category = db.Column(db.String(80), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    standard_ref = db.Column(db.String(60), nullable=False, default='BIS-NCVT-ISO9001')
    checklist_items_json = db.Column(db.Text, nullable=False)
    min_pass_score_pct = db.Column(db.Numeric(5, 2), nullable=False, default=100.00)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'template_code': self.template_code,
            'device_category': self.device_category,
            'title': self.title,
            'standard_ref': self.standard_ref,
            'checklist_items': _safe_json(self.checklist_items_json, []),
            'min_pass_score_pct': float(self.min_pass_score_pct or 100),
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class QAInspectionRun(db.Model):
    __tablename__ = 'qa_inspection_runs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    audit_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    booking_id = db.Column(db.String(40), nullable=False, index=True)
    technician_id = db.Column(
        db.Integer,
        db.ForeignKey('technicians.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    device_category = db.Column(db.String(80), nullable=False, index=True)
    template_id = db.Column(
        db.Integer,
        db.ForeignKey('qa_audit_templates.id', ondelete='SET NULL'),
        nullable=True,
    )
    sampling_reason = db.Column(db.String(40), nullable=False, default='ROUTINE_SAMPLE')
    checklist_responses_json = db.Column(db.Text, nullable=False)
    telemetry_metrics_json = db.Column(db.Text, nullable=False, default='{}')
    compliance_score_pct = db.Column(db.Numeric(5, 2), nullable=False)
    passed = db.Column(db.Boolean, nullable=False, index=True)
    failed_items_json = db.Column(db.Text, nullable=False, default='[]')
    auditor_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    remarks = db.Column(db.Text, nullable=True)
    audited_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'audit_code': self.audit_code,
            'booking_id': self.booking_id,
            'technician_id': self.technician_id,
            'device_category': self.device_category,
            'template_id': self.template_id,
            'sampling_reason': self.sampling_reason,
            'checklist_responses': _safe_json(self.checklist_responses_json, {}),
            'telemetry_metrics': _safe_json(self.telemetry_metrics_json, {}),
            'compliance_score_pct': float(self.compliance_score_pct or 0),
            'passed': bool(self.passed),
            'failed_items': _safe_json(self.failed_items_json, []),
            'auditor_user_id': self.auditor_user_id,
            'remarks': self.remarks,
            'audited_at': self.audited_at.isoformat() if self.audited_at else None,
        }


class CAPAReworkOrder(db.Model):
    __tablename__ = 'capa_rework_orders'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    capa_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    qa_run_id = db.Column(
        db.Integer,
        db.ForeignKey('qa_inspection_runs.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    booking_id = db.Column(db.String(40), nullable=False, index=True)
    technician_id = db.Column(
        db.Integer,
        db.ForeignKey('technicians.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    severity = db.Column(db.Enum(*CAPA_SEVERITIES, name='capa_severities'), nullable=False, default='MAJOR')
    defect_summary = db.Column(db.Text, nullable=False)
    root_cause_category = db.Column(db.String(60), nullable=True)
    corrective_action = db.Column(db.Text, nullable=True)
    preventive_action = db.Column(db.Text, nullable=True)
    status = db.Column(
        db.Enum(*CAPA_STATUSES, name='capa_statuses'),
        nullable=False,
        default='OPEN',
        index=True,
    )
    customer_revisit_required = db.Column(db.Boolean, nullable=False, default=True)
    assigned_owner_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    verified_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    closed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'capa_code': self.capa_code,
            'qa_run_id': self.qa_run_id,
            'booking_id': self.booking_id,
            'technician_id': self.technician_id,
            'severity': self.severity,
            'defect_summary': self.defect_summary,
            'root_cause_category': self.root_cause_category,
            'corrective_action': self.corrective_action,
            'preventive_action': self.preventive_action,
            'status': self.status,
            'customer_revisit_required': bool(self.customer_revisit_required),
            'assigned_owner_user_id': self.assigned_owner_user_id,
            'verified_by_user_id': self.verified_by_user_id,
            'closed_at': self.closed_at.isoformat() if self.closed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class TechnicianQualityHold(db.Model):
    __tablename__ = 'technician_quality_holds'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    technician_id = db.Column(
        db.Integer,
        db.ForeignKey('technicians.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    reason = db.Column(db.Text, nullable=False)
    failed_audit_count_30d = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(
        db.Enum(*HOLD_STATUSES, name='tech_quality_hold_statuses'),
        nullable=False,
        default='ACTIVE_HOLD',
        index=True,
    )
    reinstatement_notes = db.Column(db.Text, nullable=True)
    approved_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    reinstated_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'technician_id': self.technician_id,
            'reason': self.reason,
            'failed_audit_count_30d': self.failed_audit_count_30d,
            'status': self.status,
            'reinstatement_notes': self.reinstatement_notes,
            'approved_by_user_id': self.approved_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'reinstated_at': self.reinstated_at.isoformat() if self.reinstated_at else None,
        }
