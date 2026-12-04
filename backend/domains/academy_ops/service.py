"""
FIXCONNECT - Academy LMS, Practical Signoff & Toolkit Calibration Service
"""

from datetime import date, datetime, timedelta, timezone
import uuid
from typing import Any, Dict, List, Optional

from backend.extensions import db
from backend.models import User
from backend.services.technician_training_academy_service import TechnicianTrainingAcademyService
from backend.domains.academy_ops.calibration_engine import (
    SAFETY_CRITICAL_TOOLS,
    assess_toolkit_calibration_state,
    compute_calibration_due_date,
    evaluate_assessment_with_curriculum,
    evaluate_dispatch_eligibility,
    evaluate_practical_verdict,
)
from backend.domains.academy_ops.models import (
    AcademyCourse,
    PracticalSignoff,
    TechnicianEnrollment,
    ToolkitAsset,
    ToolkitCalibrationLog,
)
from backend.domains.academy_ops.validators import (
    AcademyOpsError,
    validate_calibration_payload,
    validate_course_payload,
    validate_signoff_payload,
    validate_toolkit_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class AcademyOpsService:
    """Persisted technician upskilling, practical assessments, and calibrated tool governance."""

    @staticmethod
    def sync_curriculum_courses() -> List[Dict[str, Any]]:
        """Seeds canonical curriculum modules into academy_courses idempotently."""
        created_or_existing = []
        for code, info in TechnicianTrainingAcademyService.TRAINING_CURRICULUM.items():
            course = AcademyCourse.query.filter_by(course_code=code).first()
            if not course:
                cat = info.get('category', 'AIR_CONDITIONER')
                course = AcademyCourse(
                    course_code=code,
                    title=info['title'],
                    category=cat,
                    duration_hours=int(info.get('duration_hours', 6)),
                    passing_score_pct=float(info.get('passing_score_pct', 80.0)),
                    badge_name=info['badge'],
                    requires_practical_signoff=True,
                    is_mandatory_safety=(code == 'MOD_HVAC_02'),
                    active=True,
                )
                db.session.add(course)
            created_or_existing.append(course)
        db.session.commit()
        return [c.to_dict() for c in created_or_existing]

    @staticmethod
    def create_course(payload: Dict[str, Any]) -> Dict[str, Any]:
        clean = validate_course_payload(payload)
        if AcademyCourse.query.filter_by(course_code=clean['course_code']).first():
            raise AcademyOpsError(f"Course {clean['course_code']} already exists", status_code=409)
        course = AcademyCourse(**clean)
        db.session.add(course)
        db.session.commit()
        return course.to_dict()

    @staticmethod
    def list_courses(active_only: bool = True) -> List[Dict[str, Any]]:
        query = AcademyCourse.query
        if active_only:
            query = query.filter_by(active=True)
        rows = query.order_by(AcademyCourse.course_code.asc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def enroll_technician(course_id: int, *, technician_id: int) -> Dict[str, Any]:
        course = db.session.get(AcademyCourse, course_id)
        if not course or not course.active:
            raise AcademyOpsError("Active course not found", status_code=404)

        tech = db.session.get(User, technician_id)
        if not tech:
            raise AcademyOpsError("Technician account not found", status_code=404)

        existing = TechnicianEnrollment.query.filter_by(
            technician_id=technician_id,
            course_id=course.id,
        ).first()
        if existing and existing.status in ('ENROLLED', 'THEORY_PASSED', 'PRACTICAL_PENDING', 'CERTIFIED'):
            raise AcademyOpsError("Technician already has an active or completed enrollment", status_code=409)

        enrollment = TechnicianEnrollment(
            enrollment_ref=_gen_ref('ENR'),
            technician_id=technician_id,
            course_id=course.id,
            status='ENROLLED',
        )
        db.session.add(enrollment)
        db.session.commit()
        return enrollment.to_dict()

    @staticmethod
    def submit_theory_exam(
        enrollment_id: int,
        payload: Dict[str, Any],
        *,
        actor_user_id: int,
        actor_role: str,
    ) -> Dict[str, Any]:
        enrollment = db.session.get(TechnicianEnrollment, enrollment_id)
        if not enrollment:
            raise AcademyOpsError("Enrollment not found", status_code=404)
        if actor_role != 'admin' and enrollment.technician_id != actor_user_id:
            raise AcademyOpsError("Forbidden: cannot submit exam for another technician", status_code=403)
        if enrollment.status == 'CERTIFIED':
            raise AcademyOpsError("Enrollment is already CERTIFIED", status_code=409)

        course = db.session.get(AcademyCourse, enrollment.course_id)
        answers = payload.get('answers') or {}
        if not isinstance(answers, dict):
            raise AcademyOpsError("answers must be a mapping of question_id -> option_index")

        eval_res = evaluate_assessment_with_curriculum(
            course_code=course.course_code,
            passing_score_pct=course.passing_score_pct,
            answers=answers,
            self_reported_score=payload.get('score_pct'),
        )
        enrollment.attempts_count += 1
        enrollment.exam_score_pct = eval_res['score_pct']

        if eval_res['passed']:
            if course.requires_practical_signoff:
                enrollment.status = 'PRACTICAL_PENDING'
            else:
                enrollment.status = 'CERTIFIED'
                enrollment.certified_at = _utcnow()
                enrollment.expires_at = date.today() + timedelta(days=365)
                enrollment.certificate_id = f"CERT-{course.course_code}-{enrollment.technician_id}-{enrollment.id}"
        else:
            enrollment.status = 'FAILED'

        db.session.commit()
        return enrollment.to_dict()

    @staticmethod
    def record_practical_signoff(
        enrollment_id: int,
        payload: Dict[str, Any],
        *,
        supervisor_user_id: int,
    ) -> Dict[str, Any]:
        enrollment = db.session.get(TechnicianEnrollment, enrollment_id)
        if not enrollment:
            raise AcademyOpsError("Enrollment not found", status_code=404)
        if enrollment.status not in ('PRACTICAL_PENDING', 'THEORY_PASSED', 'FAILED'):
            raise AcademyOpsError(f"Practical signoff requires passed theory exam (status: {enrollment.status})")

        clean = validate_signoff_payload(payload)
        verdict = evaluate_practical_verdict(
            lab_score_pct=clean['lab_score_pct'],
            safety_checklist_passed=clean['safety_checklist_passed'],
        )
        signoff = PracticalSignoff(
            signoff_ref=_gen_ref('LAB'),
            enrollment_id=enrollment.id,
            technician_id=enrollment.technician_id,
            supervisor_user_id=supervisor_user_id,
            lab_score_pct=clean['lab_score_pct'],
            safety_checklist_passed=clean['safety_checklist_passed'],
            remarks=clean['remarks'],
            verdict=verdict,
        )
        db.session.add(signoff)

        course = db.session.get(AcademyCourse, enrollment.course_id)
        if verdict == 'PASSED':
            enrollment.status = 'CERTIFIED'
            enrollment.certified_at = _utcnow()
            enrollment.expires_at = date.today() + timedelta(days=365)
            enrollment.certificate_id = f"CERT-{course.course_code}-{enrollment.technician_id}-{enrollment.id}"
        else:
            enrollment.status = 'PRACTICAL_PENDING'

        db.session.commit()
        return {'signoff': signoff.to_dict(), 'enrollment': enrollment.to_dict()}

    @staticmethod
    def list_enrollments(
        *,
        technician_id: Optional[int] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = TechnicianEnrollment.query
        if technician_id is not None:
            query = query.filter_by(technician_id=technician_id)
        if status:
            query = query.filter_by(status=status.upper())
        rows = query.order_by(TechnicianEnrollment.enrolled_at.desc(), TechnicianEnrollment.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def register_toolkit(payload: Dict[str, Any]) -> Dict[str, Any]:
        clean = validate_toolkit_payload(payload)
        if ToolkitAsset.query.filter_by(asset_tag=clean['asset_tag']).first():
            raise AcademyOpsError(f"asset_tag {clean['asset_tag']} already exists", status_code=409)
        if ToolkitAsset.query.filter_by(serial_number=clean['serial_number']).first():
            raise AcademyOpsError(f"serial_number {clean['serial_number']} already exists", status_code=409)

        due = None
        if clean['requires_calibration'] and clean['last_calibrated_on']:
            due = compute_calibration_due_date(clean['last_calibrated_on'], clean['calibration_interval_days'])

        asset = ToolkitAsset(
            asset_tag=clean['asset_tag'],
            tool_type=clean['tool_type'],
            brand_model=clean['brand_model'],
            serial_number=clean['serial_number'],
            requires_calibration=clean['requires_calibration'],
            calibration_interval_days=clean['calibration_interval_days'],
            last_calibrated_on=clean['last_calibrated_on'],
            next_calibration_due=due,
            status='AVAILABLE',
        )
        db.session.add(asset)
        db.session.commit()
        return asset.to_dict()

    @staticmethod
    def assign_toolkit(toolkit_id: int, *, technician_id: int, as_of: Optional[date] = None) -> Dict[str, Any]:
        asset = db.session.get(ToolkitAsset, toolkit_id)
        if not asset:
            raise AcademyOpsError("Toolkit asset not found", status_code=404)
        if asset.status == 'LOCKED_OUT':
            raise AcademyOpsError("Cannot issue a LOCKED_OUT toolkit before passing calibration", status_code=409)

        tech = db.session.get(User, technician_id)
        if not tech:
            raise AcademyOpsError("Target technician not found", status_code=404)

        check_date = as_of or date.today()
        if asset.requires_calibration and asset.next_calibration_due and check_date > asset.next_calibration_due:
            raise AcademyOpsError(
                f"Toolkit calibration expired on {asset.next_calibration_due.isoformat()}; recalibrate before issuance",
                status_code=409,
            )

        asset.assigned_technician_id = technician_id
        asset.assigned_at = _utcnow()
        asset.status = 'ISSUED'
        db.session.commit()
        return asset.to_dict()

    @staticmethod
    def record_calibration(
        toolkit_id: int,
        payload: Dict[str, Any],
        *,
        actor_user_id: int,
    ) -> Dict[str, Any]:
        asset = db.session.get(ToolkitAsset, toolkit_id)
        if not asset:
            raise AcademyOpsError("Toolkit asset not found", status_code=404)

        clean = validate_calibration_payload(payload)
        next_due = compute_calibration_due_date(clean['calibrated_on'], asset.calibration_interval_days)

        log = ToolkitCalibrationLog(
            calibration_ref=_gen_ref('CAL'),
            toolkit_id=asset.id,
            calibrated_by_lab=clean['calibrated_by_lab'],
            certificate_number=clean['certificate_number'],
            calibrated_on=clean['calibrated_on'],
            next_due_on=next_due,
            drift_deviation_pct=clean['drift_deviation_pct'],
            passed=clean['passed'],
            recorded_by_user_id=actor_user_id,
        )
        db.session.add(log)

        asset.last_calibrated_on = clean['calibrated_on']
        asset.next_calibration_due = next_due
        if not clean['passed']:
            asset.status = 'LOCKED_OUT'
        elif asset.assigned_technician_id:
            asset.status = 'ISSUED'
        else:
            asset.status = 'AVAILABLE'

        db.session.commit()
        return {'calibration_log': log.to_dict(), 'toolkit': asset.to_dict()}

    @staticmethod
    def run_calibration_lockout_sweep(*, as_of: Optional[date] = None) -> Dict[str, Any]:
        check_date = as_of or date.today()
        issued_tools = ToolkitAsset.query.filter(ToolkitAsset.status.in_(['ISSUED', 'AVAILABLE', 'CALIBRATION_DUE'])).all()
        locked_out = []
        marked_due = []

        for asset in issued_tools:
            state = assess_toolkit_calibration_state(
                tool_type=asset.tool_type,
                requires_calibration=asset.requires_calibration,
                next_calibration_due=asset.next_calibration_due,
                as_of_date=check_date,
                last_passed=True,
            )
            if state['recommended_status'] == 'LOCKED_OUT' and asset.status != 'LOCKED_OUT':
                asset.status = 'LOCKED_OUT'
                locked_out.append(asset.to_dict())
            elif state['recommended_status'] == 'CALIBRATION_DUE' and asset.status != 'CALIBRATION_DUE':
                asset.status = 'CALIBRATION_DUE'
                marked_due.append(asset.to_dict())

        db.session.commit()
        return {
            'as_of': check_date.isoformat(),
            'locked_out_count': len(locked_out),
            'calibration_due_count': len(marked_due),
            'locked_out_assets': locked_out,
        }

    @staticmethod
    def get_technician_readiness(technician_id: int, *, as_of: Optional[date] = None) -> Dict[str, Any]:
        check_date = as_of or date.today()
        tools = ToolkitAsset.query.filter_by(assigned_technician_id=technician_id).all()
        locked_tools = []
        overdue_safety = []
        for t in tools:
            if t.status == 'LOCKED_OUT':
                locked_tools.append(t.to_dict())
            elif (
                t.tool_type in SAFETY_CRITICAL_TOOLS
                and t.requires_calibration
                and t.next_calibration_due
                and check_date > t.next_calibration_due
            ):
                overdue_safety.append(t.to_dict())

        mandatory_courses = AcademyCourse.query.filter_by(active=True, is_mandatory_safety=True).all()
        certs = TechnicianEnrollment.query.filter_by(technician_id=technician_id, status='CERTIFIED').all()
        certified_course_ids = {
            c.course_id for c in certs if c.expires_at is None or c.expires_at >= check_date
        }
        missing_mandatory = [
            f"{mc.course_code} ({mc.title})" for mc in mandatory_courses if mc.id not in certified_course_ids
        ]

        readiness = evaluate_dispatch_eligibility(
            locked_tools=locked_tools,
            overdue_safety_tools=overdue_safety,
            missing_mandatory_courses=missing_mandatory,
        )
        readiness['technician_id'] = technician_id
        readiness['assigned_toolkits'] = [t.to_dict() for t in tools]
        return readiness

    @staticmethod
    def list_toolkits(*, technician_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        query = ToolkitAsset.query
        if technician_id is not None:
            query = query.filter_by(assigned_technician_id=technician_id)
        if status:
            query = query.filter_by(status=status.upper())
        rows = query.order_by(ToolkitAsset.asset_tag.asc()).all()
        return [r.to_dict() for r in rows]
