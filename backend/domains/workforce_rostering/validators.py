"""
FIXCONNECT - Workforce Rostering Input Validators
"""

from datetime import date
from typing import Any, Dict

from backend.domains.workforce_rostering.models import (
    LEAVE_REQUEST_TYPES,
    SHIFT_SLOTS,
)


class WorkforceRosteringError(Exception):
    """Typed domain error for Workforce Rostering, Leave & Shift Swaps."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def parse_iso_date(value: Any, field: str) -> date:
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not value.strip():
        raise WorkforceRosteringError(f"'{field}' is required in YYYY-MM-DD format")
    try:
        return date.fromisoformat(value.strip()[:10])
    except ValueError as exc:
        raise WorkforceRosteringError(f"Invalid ISO date format for '{field}'") from exc


def _parse_positive_int(value: Any, field: str) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise WorkforceRosteringError(f"'{field}' must be a valid integer") from exc
    if parsed <= 0:
        raise WorkforceRosteringError(f"'{field}' must be a positive integer")
    return parsed


def validate_shift_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    technician_id = _parse_positive_int(data.get('technician_id'), 'technician_id')
    shift_date = parse_iso_date(data.get('shift_date'), 'shift_date')
    slot = str(data.get('slot') or '').strip().upper()
    if slot not in SHIFT_SLOTS:
        raise WorkforceRosteringError(f"slot must be one of {SHIFT_SLOTS}")

    zone_code = str(data.get('zone_code') or '').strip()
    if len(zone_code) < 2 or len(zone_code) > 60:
        raise WorkforceRosteringError("zone_code must be between 2 and 60 characters")

    return {
        'technician_id': technician_id,
        'shift_date': shift_date,
        'slot': slot,
        'zone_code': zone_code,
    }


def validate_leave_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    request_type = str(data.get('request_type') or '').strip().upper()
    if request_type not in LEAVE_REQUEST_TYPES:
        raise WorkforceRosteringError(f"request_type must be one of {LEAVE_REQUEST_TYPES}")

    start_date = parse_iso_date(data.get('start_date'), 'start_date')
    end_date = parse_iso_date(data.get('end_date') or start_date, 'end_date')
    if end_date < start_date:
        raise WorkforceRosteringError("end_date cannot be earlier than start_date")

    span_days = (end_date - start_date).days + 1
    if span_days > 30:
        raise WorkforceRosteringError("Leave/comp-off request span cannot exceed 30 days")

    raw_units = data.get('hours_or_days')
    if raw_units is None or raw_units == '':
        hours_or_days = float(span_days)
    else:
        try:
            hours_or_days = float(raw_units)
        except (TypeError, ValueError) as exc:
            raise WorkforceRosteringError("hours_or_days must be numeric") from exc
        if hours_or_days < 0.5 or hours_or_days > 30.0:
            raise WorkforceRosteringError("hours_or_days must be between 0.5 and 30.0")

    reason = str(data.get('reason') or '').strip()
    if len(reason) < 4 or len(reason) > 500:
        raise WorkforceRosteringError("reason must be between 4 and 500 characters")

    return {
        'request_type': request_type,
        'start_date': start_date,
        'end_date': end_date,
        'hours_or_days': round(hours_or_days, 2),
        'reason': reason,
    }


def validate_decision(value: Any, allowed: tuple, field: str = 'decision') -> str:
    decision = str(value or '').strip().upper()
    if decision not in allowed:
        raise WorkforceRosteringError(f"{field} must be one of {allowed}")
    return decision


def validate_swap_offer_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    shift_id = _parse_positive_int(data.get('shift_id'), 'shift_id')
    target_tech_id = _parse_positive_int(data.get('target_tech_id'), 'target_tech_id')
    reason = str(data.get('reason') or '').strip()
    if len(reason) < 4 or len(reason) > 500:
        raise WorkforceRosteringError("reason must be between 4 and 500 characters")
    return {
        'shift_id': shift_id,
        'target_tech_id': target_tech_id,
        'reason': reason,
    }
