"""
FIXCONNECT - Quality Operations Business Service
"""

from datetime import datetime, timedelta, timezone
import json
import uuid

from backend.extensions import db
from backend.models import Technician
from backend.domains.quality_ops.auditor import (
    evaluate_audit_run,
    evaluate_sampling_decision,
    export_qa_runs_csv,
)
from backend.domains.quality_ops.models import (
    CAPAReworkOrder,
    QAAuditTemplate,
    QAInspectionRun,
    TechnicianQualityHold,
)
from backend.domains.quality_ops.validators import (
    QualityNotFoundError,
    QualityStateError,
    QualityValidationError,
    validate_capa_transition,
    validate_checklist_items,
    validate_severity,
    validate_template_code,
)

REPEAT_DEFECT_HOLD_THRESHOLD = 2


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class QualityOpsService:
    """Persistent QA audits, risk-weighted sampling, CAPA rework, and technician quality holds."""

    @staticmethod
    def create_template(payload: dict, actor_user_id: int | None = None) -> dict:
        if not isinstance(payload, dict):
            raise QualityValidationError("JSON payload required.")
        code = validate_template_code(payload.get('template_code'))
        if QAAuditTemplate.query.filter_by(template_code=code).first():
            raise QualityStateError(f"Template code '{code}' already exists.")

        cat = str(payload.get('device_category') or '').strip().upper()
        title = str(payload.get('title') or '').strip()
        if not cat or len(title) < 3:
            raise QualityValidationError("device_category and title (>=3 chars) are required.")

        items = validate_checklist_items(payload.get('checklist_items'))
        min_score = float(payload.get('min_pass_score_pct', 100.0))
        if min_score < 50.0 or min_score > 100.0:
            raise QualityValidationError("min_pass_score_pct must be between 50 and 100.")

        tpl = QAAuditTemplate(
            template_code=code,
            device_category=cat,
            title=title,
            standard_ref=str(payload.get('standard_ref') or 'BIS-NCVT-ISO9001')[:60],
            checklist_items_json=json.dumps(items),
            min_pass_score_pct=min_score,
            created_by_user_id=actor_user_id,
        )
        db.session.add(tpl)
        db.session.commit()
        return tpl.to_dict()

    @staticmethod
    def list_templates() -> list[dict]:
        return [t.to_dict() for t in QAAuditTemplate.query.order_by(QAAuditTemplate.id.desc()).all()]

    @staticmethod
    def check_sampling(booking_id: str, technician_id: int | None = None, job_amount: float = 0.0) -> dict:
        if not booking_id:
            raise QualityValidationError("booking_id is required for sampling evaluation.")
        has_defect = False
        if technician_id is not None:
            cutoff = _utcnow() - timedelta(days=30)
            has_defect = QAInspectionRun.query.filter(
                QAInspectionRun.technician_id == technician_id,
                QAInspectionRun.passed.is_(False),
                QAInspectionRun.audited_at >= cutoff,
            ).count() > 0
        return evaluate_sampling_decision(
            booking_id=booking_id,
            job_amount=job_amount,
            has_prior_tech_defect=has_defect,
        )

    @staticmethod
    def submit_inspection_run(payload: dict, auditor_user_id: int | None = None) -> dict:
        if not isinstance(payload, dict):
            raise QualityValidationError("JSON payload required.")
        booking_id = str(payload.get('booking_id') or '').strip()
        if not booking_id:
            raise QualityValidationError("booking_id is required.")

        try:
            tech_id = int(payload.get('technician_id'))
        except (TypeError, ValueError) as exc:
            raise QualityValidationError("technician_id must be a valid integer.") from exc

        if not db.session.get(Technician, tech_id):
            raise QualityNotFoundError(f"Technician {tech_id} not found.")

        template = None
        if payload.get('template_id') is not None:
            template = db.session.get(QAAuditTemplate, int(payload['template_id']))
            if not template:
                raise QualityNotFoundError(f"QA template {payload['template_id']} not found.")

        cat = str(payload.get('device_category') or (template.device_category if template else 'AIR_CONDITIONER')).strip().upper()
        min_score = float(template.min_pass_score_pct) if template else 100.0
        responses = payload.get('checklist_responses') or {}
        telemetry = payload.get('telemetry_metrics') or {}

        eval_res = evaluate_audit_run(
            device_category=cat,
            checklist_responses=responses,
            telemetry_metrics=telemetry,
            custom_template=template,
            min_pass_score_pct=min_score,
        )

        now = _utcnow()
        run = QAInspectionRun(
            audit_code=f"QA-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}",
            booking_id=booking_id,
            technician_id=tech_id,
            device_category=eval_res['device_category'],
            template_id=template.id if template else None,
            sampling_reason=str(payload.get('sampling_reason') or 'ROUTINE_SAMPLE')[:40],
            checklist_responses_json=json.dumps(responses),
            telemetry_metrics_json=json.dumps(telemetry),
            compliance_score_pct=eval_res['compliance_score_pct'],
            passed=eval_res['passed'],
            failed_items_json=json.dumps(eval_res['failed_items']),
            auditor_user_id=auditor_user_id,
            remarks=str(payload.get('remarks') or '')[:1000] or None,
            audited_at=now,
        )
        db.session.add(run)
        db.session.flush()

        capa_created = None
        hold_triggered = None
        if not eval_res['passed']:
            sev = validate_severity(payload.get('failure_severity') or ('CRITICAL_SAFETY' if any('TELEMETRY' in f for f in eval_res['failed_items']) else 'MAJOR'))
            capa = CAPAReworkOrder(
                capa_code=f"CAPA-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}",
                qa_run_id=run.id,
                booking_id=booking_id,
                technician_id=tech_id,
                severity=sev,
                defect_summary='; '.join(eval_res['failed_items']),
                status='OPEN',
                customer_revisit_required=bool(payload.get('customer_revisit_required', True)),
                assigned_owner_user_id=auditor_user_id,
                created_at=now,
                updated_at=now,
            )
            db.session.add(capa)
            db.session.flush()
            capa_created = capa.to_dict()

            cutoff = now - timedelta(days=30)
            recent_fails = QAInspectionRun.query.filter(
                QAInspectionRun.technician_id == tech_id,
                QAInspectionRun.passed.is_(False),
                QAInspectionRun.audited_at >= cutoff,
            ).count()
            active_hold = TechnicianQualityHold.query.filter(
                TechnicianQualityHold.technician_id == tech_id,
                TechnicianQualityHold.status.in_(('ACTIVE_HOLD', 'RETRAINING_REQUIRED')),
            ).first()
            if recent_fails >= REPEAT_DEFECT_HOLD_THRESHOLD and active_hold is None:
                hold = TechnicianQualityHold(
                    technician_id=tech_id,
                    reason=f"Auto-hold triggered after {recent_fails} failed QA audits within 30 days (latest {run.audit_code}).",
                    failed_audit_count_30d=recent_fails,
                    status='RETRAINING_REQUIRED',
                    created_at=now,
                )
                db.session.add(hold)
                db.session.flush()
                hold_triggered = hold.to_dict()

        db.session.commit()
        return {
            'audit_run': run.to_dict(),
            'capa_created': capa_created,
            'quality_hold_triggered': hold_triggered,
        }

    @staticmethod
    def list_runs(passed: bool | None = None, technician_id: int | None = None) -> list[dict]:
        query = QAInspectionRun.query
        if passed is not None:
            query = query.filter(QAInspectionRun.passed.is_(passed))
        if technician_id is not None:
            query = query.filter_by(technician_id=technician_id)
        return [r.to_dict() for r in query.order_by(QAInspectionRun.id.desc()).all()]

    @staticmethod
    def update_capa(capa_id: int, payload: dict, actor_user_id: int | None = None) -> dict:
        capa = db.session.get(CAPAReworkOrder, capa_id)
        if not capa:
            raise QualityNotFoundError(f"CAPA rework order {capa_id} not found.")

        target = validate_capa_transition(capa.status, payload.get('status'))
        if target == 'ROOT_CAUSE_ASSIGNED' and not str(payload.get('root_cause_category') or '').strip():
            raise QualityValidationError("root_cause_category is required when assigning root cause.")
        if target in ('REWORK_IN_PROGRESS', 'VERIFIED_CLOSED') and payload.get('corrective_action'):
            capa.corrective_action = str(payload['corrective_action']).strip()
        if payload.get('root_cause_category'):
            capa.root_cause_category = str(payload['root_cause_category']).strip()[:60]
        if payload.get('preventive_action'):
            capa.preventive_action = str(payload['preventive_action']).strip()
        if target == 'VERIFIED_CLOSED':
            if not capa.corrective_action:
                raise QualityValidationError("corrective_action is required before closing CAPA as VERIFIED_CLOSED.")
            capa.verified_by_user_id = actor_user_id
            capa.closed_at = _utcnow()

        capa.status = target
        capa.updated_at = _utcnow()
        db.session.commit()
        return capa.to_dict()

    @staticmethod
    def list_capas(status: str | None = None, technician_id: int | None = None) -> list[dict]:
        query = CAPAReworkOrder.query
        if status:
            query = query.filter_by(status=status.strip().upper())
        if technician_id is not None:
            query = query.filter_by(technician_id=technician_id)
        return [c.to_dict() for c in query.order_by(CAPAReworkOrder.id.desc()).all()]

    @staticmethod
    def reinstate_hold(hold_id: int, notes: str, actor_user_id: int | None = None) -> dict:
        hold = db.session.get(TechnicianQualityHold, hold_id)
        if not hold:
            raise QualityNotFoundError(f"Technician quality hold {hold_id} not found.")
        if hold.status == 'REINSTATED':
            raise QualityStateError("Quality hold is already REINSTATED.")

        open_capas = CAPAReworkOrder.query.filter(
            CAPAReworkOrder.technician_id == hold.technician_id,
            CAPAReworkOrder.status != 'VERIFIED_CLOSED',
        ).count()
        if open_capas > 0:
            raise QualityStateError(
                f"Cannot reinstate technician {hold.technician_id}: {open_capas} CAPA rework order(s) remain unclosed."
            )
        if len(str(notes or '').strip()) < 5:
            raise QualityValidationError("reinstatement_notes (>=5 chars) are required.")

        hold.status = 'REINSTATED'
        hold.reinstatement_notes = str(notes).strip()
        hold.approved_by_user_id = actor_user_id
        hold.reinstated_at = _utcnow()
        db.session.commit()
        return hold.to_dict()

    @staticmethod
    def list_holds() -> list[dict]:
        return [h.to_dict() for h in TechnicianQualityHold.query.order_by(TechnicianQualityHold.id.desc()).all()]

    @staticmethod
    def overview_metrics() -> dict:
        runs = QAInspectionRun.query.all()
        total = len(runs)
        passed = sum(1 for r in runs if r.passed)
        open_capas = CAPAReworkOrder.query.filter(CAPAReworkOrder.status != 'VERIFIED_CLOSED').count()
        active_holds = TechnicianQualityHold.query.filter(
            TechnicianQualityHold.status.in_(('ACTIVE_HOLD', 'RETRAINING_REQUIRED'))
        ).count()
        pass_rate = round((passed / total) * 100.0, 2) if total > 0 else 100.0
        return {
            'total_audits': total,
            'passed_audits': passed,
            'failed_audits': total - passed,
            'qa_pass_rate_pct': pass_rate,
            'open_capa_count': open_capas,
            'active_quality_holds': active_holds,
        }

    @staticmethod
    def export_runs_csv() -> str:
        return export_qa_runs_csv(QAInspectionRun.query.order_by(QAInspectionRun.id.asc()).all())
