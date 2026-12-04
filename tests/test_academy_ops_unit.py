"""
Unit tests for Academy Assessment, Practical Signoffs & Toolkit Calibration Lockout Engine.
"""

from datetime import date, timedelta
import pytest

from backend.domains.academy_ops.calibration_engine import (
    assess_toolkit_calibration_state,
    compute_calibration_due_date,
    evaluate_assessment_with_curriculum,
    evaluate_dispatch_eligibility,
    evaluate_practical_verdict,
)
from backend.domains.academy_ops.validators import AcademyOpsError, validate_course_payload, validate_toolkit_payload


def test_curriculum_assessment_and_practical_verdicts():
    res = evaluate_assessment_with_curriculum(
        course_code="MOD_HVAC_02",
        passing_score_pct=85.0,
        answers={"Q1": 1, "Q2": 1},
    )
    assert res["passed"] is True
    assert res["score_pct"] == 100.0

    assert evaluate_practical_verdict(lab_score_pct=82.0, safety_checklist_passed=True) == "PASSED"
    assert evaluate_practical_verdict(lab_score_pct=95.0, safety_checklist_passed=False) == "RETEST_REQUIRED"


def test_calibration_lockout_and_dispatch_eligibility():
    today = date.today()
    due = compute_calibration_due_date(today - timedelta(days=200), 180)
    assert due < today

    safety_state = assess_toolkit_calibration_state(
        tool_type="MANIFOLD_GAUGE_R32",
        requires_calibration=True,
        next_calibration_due=due,
        as_of_date=today,
        last_passed=True,
    )
    assert safety_state["recommended_status"] == "LOCKED_OUT"

    non_safety_state = assess_toolkit_calibration_state(
        tool_type="TDS_EC_METER",
        requires_calibration=True,
        next_calibration_due=due,
        as_of_date=today,
        last_passed=True,
    )
    assert non_safety_state["recommended_status"] == "CALIBRATION_DUE"

    eligibility = evaluate_dispatch_eligibility(
        locked_tools=[{"asset_tag": "TOOL-1", "tool_type": "MANIFOLD_GAUGE_R32"}],
        overdue_safety_tools=[],
        missing_mandatory_courses=["MOD_HVAC_02 (R32 Safety)"],
    )
    assert eligibility["dispatch_eligible"] is False
    assert eligibility["lockout_active"] is True
    assert len(eligibility["blocking_reasons"]) == 2


def test_academy_payload_validation_rejects_invalid_inputs():
    with pytest.raises(AcademyOpsError):
        validate_course_payload({"course_code": "A", "title": "x", "badge_name": "y", "category": "INVALID"})
    with pytest.raises(AcademyOpsError):
        validate_toolkit_payload(
            {
                "asset_tag": "TOOL-10",
                "tool_type": "INVALID_TOOL",
                "brand_model": "Fluke 117",
                "serial_number": "FLK-901",
            }
        )
