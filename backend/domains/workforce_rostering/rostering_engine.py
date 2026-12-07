"""
FIXCONNECT - Workforce Rostering Calculation & Conflict Engine
Reuses TechnicianRosterService.AP_HOLIDAYS_2026 as the single source of truth
for Andhra Pradesh regional holidays.
"""

from datetime import date
from typing import Any, Dict, Iterable, List, Optional

from backend.domains.workforce_rostering.models import SHIFT_SLOTS
from backend.services.technician_roster_service import TechnicianRosterService

DEFAULT_VIJAYAWADA_ZONES = ('Circle I', 'Circle II', 'Circle III')
TIME_OFF_LEAVE_TYPES = ('CASUAL_LEAVE', 'SICK_LEAVE', 'COMP_OFF_REDEEM')
MAX_SHIFTS_PER_TECH_PER_DAY = 2


def get_holiday_metadata(target_date: date) -> Dict[str, Any]:
    """Looks up AP gazetted/festival holiday metadata from TechnicianRosterService."""
    date_str = target_date.strftime('%Y-%m-%d')
    holiday_name = TechnicianRosterService.AP_HOLIDAYS_2026.get(date_str)
    is_ap_holiday = holiday_name is not None
    is_sunday = target_date.weekday() == 6
    return {
        'date': date_str,
        'is_ap_holiday': is_ap_holiday,
        'holiday_name': holiday_name,
        'is_sunday': is_sunday,
        'is_holiday_shift': bool(is_ap_holiday or is_sunday),
    }


def calculate_overtime_multiplier(target_date: date, slot: str) -> Dict[str, Any]:
    """
    Computes holiday/weekend/standby overtime multiplier and comp-off credit eligibility.
    - AP Gazetted Holiday + EMERGENCY_STANDBY: 2.5x
    - AP Gazetted Holiday (regular slot): 2.0x
    - Sunday + EMERGENCY_STANDBY: 2.0x
    - Sunday (regular slot): 1.5x
    - Weekday + EMERGENCY_STANDBY: 1.5x
    - Weekday + EVENING: 1.15x
    - Weekday + MORNING / AFTERNOON: 1.0x
    """
    meta = get_holiday_metadata(target_date)
    slot_upper = (slot or '').upper()

    if meta['is_ap_holiday']:
        multiplier = 2.5 if slot_upper == 'EMERGENCY_STANDBY' else 2.0
    elif meta['is_sunday']:
        multiplier = 2.0 if slot_upper == 'EMERGENCY_STANDBY' else 1.5
    elif slot_upper == 'EMERGENCY_STANDBY':
        multiplier = 1.5
    elif slot_upper == 'EVENING':
        multiplier = 1.15
    else:
        multiplier = 1.0

    comp_off_credit_days = 1.0 if meta['is_holiday_shift'] else (0.5 if slot_upper == 'EMERGENCY_STANDBY' else 0.0)

    return {
        **meta,
        'overtime_multiplier': multiplier,
        'comp_off_credit_days': comp_off_credit_days,
    }


def check_technician_assignment_conflicts(
    existing_shifts: Iterable[Any],
    approved_leaves: Iterable[Any],
    shift_date: date,
    slot: str,
    exclude_shift_id: Optional[int] = None,
) -> Optional[str]:
    """
    Checks approved leave overlap, duplicate slot assignment, and daily shift fatigue limit.
    Returns None if clear, or a human-readable conflict reason.
    """
    for leave in approved_leaves:
        if (
            leave.status == 'APPROVED'
            and leave.request_type in TIME_OFF_LEAVE_TYPES
            and leave.start_date <= shift_date <= leave.end_date
        ):
            return (
                f"Technician has approved {leave.request_type} "
                f"from {leave.start_date.isoformat()} to {leave.end_date.isoformat()}"
            )

    same_day_count = 0
    for shift in existing_shifts:
        if exclude_shift_id is not None and shift.id == exclude_shift_id:
            continue
        if shift.status == 'CANCELLED':
            continue
        if shift.shift_date == shift_date:
            if shift.slot == slot:
                return f"Technician is already assigned to {slot} on {shift_date.isoformat()}"
            same_day_count += 1

    if same_day_count >= MAX_SHIFTS_PER_TECH_PER_DAY:
        return f"Technician has reached the maximum of {MAX_SHIFTS_PER_TECH_PER_DAY} active shifts on {shift_date.isoformat()}"

    return None


def calculate_comp_off_summary(leave_requests: Iterable[Any]) -> Dict[str, float]:
    """Computes earned, redeemed, pending, and available comp-off balance plus leave usage."""
    earned_approved = 0.0
    earned_pending = 0.0
    redeemed_approved = 0.0
    redeemed_pending = 0.0
    casual_used = 0.0
    sick_used = 0.0

    for req in leave_requests:
        units = float(req.hours_or_days or 0.0)
        if req.request_type == 'COMP_OFF_EARNED':
            if req.status == 'APPROVED':
                earned_approved += units
            elif req.status == 'PENDING':
                earned_pending += units
        elif req.request_type == 'COMP_OFF_REDEEM':
            if req.status == 'APPROVED':
                redeemed_approved += units
            elif req.status == 'PENDING':
                redeemed_pending += units
        elif req.request_type == 'CASUAL_LEAVE' and req.status == 'APPROVED':
            casual_used += units
        elif req.request_type == 'SICK_LEAVE' and req.status == 'APPROVED':
            sick_used += units

    available = max(0.0, earned_approved - redeemed_approved - redeemed_pending)
    return {
        'earned_approved': round(earned_approved, 2),
        'earned_pending': round(earned_pending, 2),
        'redeemed_approved': round(redeemed_approved, 2),
        'redeemed_pending': round(redeemed_pending, 2),
        'available_comp_off': round(available, 2),
        'casual_leave_used': round(casual_used, 2),
        'sick_leave_used': round(sick_used, 2),
    }


def compute_zone_coverage(shifts: Iterable[Any], target_date: date) -> Dict[str, Any]:
    """Aggregates active shift coverage by municipal zone and slot for a target date."""
    meta = get_holiday_metadata(target_date)
    zone_matrix: Dict[str, Dict[str, int]] = {
        zone: {slot: 0 for slot in SHIFT_SLOTS}
        for zone in DEFAULT_VIJAYAWADA_ZONES
    }
    total_active = 0
    checked_in = 0
    completed = 0

    for s in shifts:
        if s.shift_date != target_date or s.status == 'CANCELLED':
            continue
        if s.zone_code not in zone_matrix:
            zone_matrix[s.zone_code] = {slot: 0 for slot in SHIFT_SLOTS}
        if s.slot in zone_matrix[s.zone_code]:
            zone_matrix[s.zone_code][s.slot] += 1
        total_active += 1
        if s.status == 'CHECKED_IN':
            checked_in += 1
        elif s.status == 'COMPLETED':
            completed += 1

    understaffed_zones = [
        zone for zone, counts in zone_matrix.items()
        if sum(counts.values()) == 0
    ]

    return {
        **meta,
        'total_active_shifts': total_active,
        'checked_in_shifts': checked_in,
        'completed_shifts': completed,
        'zone_slot_matrix': zone_matrix,
        'understaffed_zones': understaffed_zones,
    }
