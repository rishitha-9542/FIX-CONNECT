"""
Unit tests for Workforce Rostering Engine (AP 2026 Holidays, Overtime, Conflicts, Comp-Off, Coverage).
"""

from datetime import date
from types import SimpleNamespace
import pytest

from backend.domains.workforce_rostering.rostering_engine import (
    calculate_comp_off_summary,
    calculate_overtime_multiplier,
    check_technician_assignment_conflicts,
    compute_zone_coverage,
)
from backend.domains.workforce_rostering.validators import (
    WorkforceRosteringError,
    validate_decision,
    validate_leave_payload,
    validate_shift_payload,
    validate_swap_offer_payload,
)
from backend.services.technician_roster_service import TechnicianRosterService


def test_ap_holiday_and_slot_overtime_multipliers():
    ugadi_date = date(2026, 3, 20)
    assert "2026-03-20" in TechnicianRosterService.AP_HOLIDAYS_2026

    ugadi_morning = calculate_overtime_multiplier(ugadi_date, "MORNING")
    assert ugadi_morning["is_ap_holiday"] is True
    assert ugadi_morning["is_holiday_shift"] is True
    assert ugadi_morning["holiday_name"] == TechnicianRosterService.AP_HOLIDAYS_2026["2026-03-20"]
    assert ugadi_morning["overtime_multiplier"] == 2.0
    assert ugadi_morning["comp_off_credit_days"] == 1.0

    ugadi_standby = calculate_overtime_multiplier(ugadi_date, "EMERGENCY_STANDBY")
    assert ugadi_standby["overtime_multiplier"] == 2.5

    sunday = date(2026, 4, 5)
    assert sunday.weekday() == 6
    sun_afternoon = calculate_overtime_multiplier(sunday, "AFTERNOON")
    assert sun_afternoon["is_sunday"] is True
    assert sun_afternoon["is_holiday_shift"] is True
    assert sun_afternoon["overtime_multiplier"] == 1.5

    monday = date(2026, 4, 6)
    assert calculate_overtime_multiplier(monday, "MORNING")["overtime_multiplier"] == 1.0
    assert calculate_overtime_multiplier(monday, "EVENING")["overtime_multiplier"] == 1.15
    standby_weekday = calculate_overtime_multiplier(monday, "EMERGENCY_STANDBY")
    assert standby_weekday["overtime_multiplier"] == 1.5
    assert standby_weekday["comp_off_credit_days"] == 0.5


def test_shift_conflict_detection_leave_duplicate_and_daily_cap():
    target_day = date(2026, 4, 15)
    approved_leave = SimpleNamespace(
        status="APPROVED",
        request_type="CASUAL_LEAVE",
        start_date=date(2026, 4, 14),
        end_date=date(2026, 4, 16),
    )
    conflict = check_technician_assignment_conflicts([], [approved_leave], target_day, "MORNING")
    assert conflict is not None
    assert "CASUAL_LEAVE" in conflict

    existing = [
        SimpleNamespace(id=1, shift_date=target_day, slot="MORNING", status="SCHEDULED"),
        SimpleNamespace(id=2, shift_date=target_day, slot="EVENING", status="CANCELLED"),
    ]
    assert check_technician_assignment_conflicts(existing, [], target_day, "MORNING") is not None
    assert check_technician_assignment_conflicts(existing, [], target_day, "EVENING") is None

    existing_two = [
        SimpleNamespace(id=1, shift_date=target_day, slot="MORNING", status="SCHEDULED"),
        SimpleNamespace(id=2, shift_date=target_day, slot="AFTERNOON", status="CHECKED_IN"),
    ]
    cap_conflict = check_technician_assignment_conflicts(existing_two, [], target_day, "EVENING")
    assert cap_conflict is not None
    assert "maximum" in cap_conflict


def test_comp_off_summary_and_zone_coverage_matrix():
    leaves = [
        SimpleNamespace(request_type="COMP_OFF_EARNED", status="APPROVED", hours_or_days=2.0),
        SimpleNamespace(request_type="COMP_OFF_EARNED", status="PENDING", hours_or_days=1.0),
        SimpleNamespace(request_type="COMP_OFF_REDEEM", status="APPROVED", hours_or_days=0.5),
        SimpleNamespace(request_type="COMP_OFF_REDEEM", status="PENDING", hours_or_days=0.5),
        SimpleNamespace(request_type="COMP_OFF_REDEEM", status="REJECTED", hours_or_days=1.0),
        SimpleNamespace(request_type="CASUAL_LEAVE", status="APPROVED", hours_or_days=1.0),
        SimpleNamespace(request_type="SICK_LEAVE", status="APPROVED", hours_or_days=1.5),
    ]
    summary = calculate_comp_off_summary(leaves)
    assert summary["earned_approved"] == 2.0
    assert summary["redeemed_approved"] == 0.5
    assert summary["redeemed_pending"] == 0.5
    assert summary["available_comp_off"] == 1.0
    assert summary["casual_leave_used"] == 1.0
    assert summary["sick_leave_used"] == 1.5

    holiday_date = date(2026, 8, 15)
    shifts = [
        SimpleNamespace(shift_date=holiday_date, zone_code="Circle I", slot="MORNING", status="CHECKED_IN"),
        SimpleNamespace(shift_date=holiday_date, zone_code="Circle I", slot="AFTERNOON", status="COMPLETED"),
        SimpleNamespace(shift_date=holiday_date, zone_code="Circle II", slot="MORNING", status="CANCELLED"),
    ]
    cov = compute_zone_coverage(shifts, holiday_date)
    assert cov["is_ap_holiday"] is True
    assert cov["total_active_shifts"] == 2
    assert cov["checked_in_shifts"] == 1
    assert cov["completed_shifts"] == 1
    assert "Circle II" in cov["understaffed_zones"]
    assert "Circle III" in cov["understaffed_zones"]


def test_rostering_validators_reject_invalid_payloads():
    with pytest.raises(WorkforceRosteringError):
        validate_shift_payload({"technician_id": 1, "shift_date": "2026-04-10", "slot": "NIGHT", "zone_code": "Circle I"})

    with pytest.raises(WorkforceRosteringError):
        validate_shift_payload({"technician_id": 0, "shift_date": "bad-date", "slot": "MORNING", "zone_code": "Circle I"})

    with pytest.raises(WorkforceRosteringError):
        validate_leave_payload({
            "request_type": "CASUAL_LEAVE",
            "start_date": "2026-04-15",
            "end_date": "2026-04-10",
            "reason": "Backwards dates",
        })

    with pytest.raises(WorkforceRosteringError):
        validate_swap_offer_payload({"shift_id": 1, "target_tech_id": 2, "reason": "no"})

    with pytest.raises(WorkforceRosteringError):
        validate_decision("MAYBE", ("APPROVE", "REJECT"))
