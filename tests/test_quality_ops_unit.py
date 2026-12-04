"""
Unit tests for Quality Ops quantitative engineering audit evaluator, risk-weighted
sampling selector, CSV export sanitization, and CAPA state machine validators.
"""

import types
import pytest

from backend.domains.quality_ops.auditor import (
    evaluate_audit_run,
    evaluate_sampling_decision,
    export_qa_runs_csv,
)
from backend.domains.quality_ops.validators import (
    QualityStateError,
    QualityValidationError,
    validate_capa_transition,
    validate_checklist_items,
)


def test_audit_evaluator_checks_mandatory_items_and_telemetry_bounds():
    all_ac = {f"AC_Q{i}": True for i in range(1, 6)}
    ok = evaluate_audit_run("AIR_CONDITIONER", all_ac, telemetry_metrics={"delta_t_c": 11.4, "suction_psi": 122.0})
    assert ok["passed"] is True
    assert ok["compliance_score_pct"] == 100.0
    assert ok["failed_items"] == []

    # Out-of-range Delta-T triggers telemetry failure even if checklist boxes ticked
    bad_telemetry = evaluate_audit_run("AIR_CONDITIONER", all_ac, telemetry_metrics={"delta_t_c": 4.2})
    assert bad_telemetry["passed"] is False
    assert any("TELEMETRY" in msg for msg in bad_telemetry["failed_items"])


def test_risk_weighted_sampling_and_csv_sanitization():
    assert evaluate_sampling_decision("BK-1", job_amount=1200, has_prior_tech_defect=True)["selected"] is True
    assert evaluate_sampling_decision("BK-2", job_amount=6500, has_prior_tech_defect=False)["reason"] == "HIGH_TICKET_THRESHOLD"

    row = types.SimpleNamespace(
        audit_code="=QA-01",
        booking_id="BK-99",
        technician_id=4,
        device_category="AIR_CONDITIONER",
        sampling_reason="HIGH_TICKET_THRESHOLD",
        compliance_score_pct=80.0,
        passed=False,
        audited_at=None,
    )
    csv_out = export_qa_runs_csv([row])
    assert "'=QA-01" in csv_out
    assert "FAIL" in csv_out


def test_capa_transitions_and_checklist_validation():
    assert validate_capa_transition("OPEN", "ROOT_CAUSE_ASSIGNED") == "ROOT_CAUSE_ASSIGNED"
    with pytest.raises(QualityStateError):
        validate_capa_transition("VERIFIED_CLOSED", "OPEN")

    with pytest.raises(QualityValidationError):
        validate_checklist_items([
            {"item_id": "Q1", "desc": "Check pressure"},
            {"item_id": "Q1", "desc": "Duplicate ID"},
        ])
