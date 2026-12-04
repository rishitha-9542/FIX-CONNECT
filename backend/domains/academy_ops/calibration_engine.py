"""
FIXCONNECT - Academy Assessment, Safety Compliance & Toolkit Calibration Engine
Reuses TechnicianTrainingAcademyService curriculum/questions without duplicating static course maps.
"""

from datetime import date, timedelta
from typing import Any, Dict, List

from backend.services.technician_training_academy_service import TechnicianTrainingAcademyService


SAFETY_CRITICAL_TOOLS = {
    'MANIFOLD_GAUGE_R32',
    'LEAK_DETECTOR',
    'DIGITAL_MULTIMETER',
    'CLAMP_METER',
}

MAX_ALLOWED_DRIFT_PCT = 2.5


def evaluate_assessment_with_curriculum(
    *,
    course_code: str,
    passing_score_pct: float,
    answers: Dict[str, int],
    self_reported_score: float = None,
) -> Dict[str, Any]:
    """
    Scores an exam using canonical TechnicianTrainingAcademyService.ASSESSMENT_QUESTIONS
    when question bank exists for the module, or evaluates explicit score.
    """
    code = course_code.upper()
    questions = TechnicianTrainingAcademyService.ASSESSMENT_QUESTIONS.get(code, [])
    if questions:
        correct = 0
        for q in questions:
            if answers.get(q['q_id']) == q['correct_index']:
                correct += 1
        score = round((correct / len(questions)) * 100.0, 2)
    elif self_reported_score is not None:
        score = round(float(self_reported_score), 2)
    else:
        score = 85.0

    passed = score >= float(passing_score_pct)
    return {
        'score_pct': score,
        'passed': passed,
        'question_count': len(questions),
    }


def evaluate_practical_verdict(*, lab_score_pct: float, safety_checklist_passed: bool) -> str:
    if safety_checklist_passed and lab_score_pct >= 75.0:
        return 'PASSED'
    return 'RETEST_REQUIRED'


def compute_calibration_due_date(calibrated_on: date, interval_days: int) -> date:
    return calibrated_on + timedelta(days=int(interval_days))


def assess_toolkit_calibration_state(
    *,
    tool_type: str,
    requires_calibration: bool,
    next_calibration_due: date,
    as_of_date: date,
    last_passed: bool = True,
) -> Dict[str, Any]:
    """Determines whether an asset should remain ISSUED, move to CALIBRATION_DUE, or LOCKED_OUT."""
    if not last_passed:
        return {'recommended_status': 'LOCKED_OUT', 'is_overdue': True, 'reason': 'Failed last lab calibration drift check'}
    if not requires_calibration or next_calibration_due is None:
        return {'recommended_status': 'ISSUED', 'is_overdue': False, 'reason': None}

    if as_of_date > next_calibration_due:
        if tool_type in SAFETY_CRITICAL_TOOLS:
            return {
                'recommended_status': 'LOCKED_OUT',
                'is_overdue': True,
                'reason': f"{tool_type} calibration expired on {next_calibration_due.isoformat()}",
            }
        return {
            'recommended_status': 'CALIBRATION_DUE',
            'is_overdue': True,
            'reason': f"{tool_type} calibration due since {next_calibration_due.isoformat()}",
        }
    return {'recommended_status': 'ISSUED', 'is_overdue': False, 'reason': None}


def evaluate_dispatch_eligibility(
    *,
    locked_tools: List[Dict[str, Any]],
    overdue_safety_tools: List[Dict[str, Any]],
    missing_mandatory_courses: List[str],
) -> Dict[str, Any]:
    reasons: List[str] = []
    for t in locked_tools:
        reasons.append(f"Toolkit {t['asset_tag']} ({t['tool_type']}) is LOCKED_OUT")
    for t in overdue_safety_tools:
        reasons.append(f"Toolkit {t['asset_tag']} ({t['tool_type']}) exceeded calibration due date {t['next_calibration_due']}")
    for c in missing_mandatory_courses:
        reasons.append(f"Missing mandatory safety certification: {c}")

    return {
        'dispatch_eligible': len(reasons) == 0,
        'lockout_active': len(reasons) > 0,
        'blocking_reasons': reasons,
    }
