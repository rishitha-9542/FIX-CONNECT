"""
FIXCONNECT - Academy LMS Validators & Input Checks
"""

from datetime import date
from typing import Any, Dict

from backend.domains.academy_ops.models import COURSE_CATEGORIES, TOOL_TYPES


class AcademyOpsError(Exception):
    """Typed domain validation error for Academy & Toolkit operations."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def parse_iso_date(value: Any, field: str) -> date:
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not value.strip():
        raise AcademyOpsError(f"'{field}' is required in YYYY-MM-DD format")
    try:
        return date.fromisoformat(value.strip()[:10])
    except ValueError as exc:
        raise AcademyOpsError(f"Invalid date format for '{field}'") from exc


def validate_course_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    code = str(data.get('course_code') or '').strip().upper()
    title = str(data.get('title') or '').strip()
    badge = str(data.get('badge_name') or '').strip()
    category = str(data.get('category') or '').strip().upper()
    if len(code) < 3 or len(title) < 4 or len(badge) < 3:
        raise AcademyOpsError("course_code, title, and badge_name are required")
    if category not in COURSE_CATEGORIES:
        raise AcademyOpsError(f"category must be one of {COURSE_CATEGORIES}")

    duration_hours = int(data.get('duration_hours') or 4)
    passing_score_pct = float(data.get('passing_score_pct') or 80.0)
    if duration_hours < 1 or duration_hours > 80:
        raise AcademyOpsError("duration_hours must be between 1 and 80")
    if passing_score_pct < 50.0 or passing_score_pct > 100.0:
        raise AcademyOpsError("passing_score_pct must be between 50 and 100")

    return {
        'course_code': code[:40],
        'title': title[:180],
        'category': category,
        'duration_hours': duration_hours,
        'passing_score_pct': passing_score_pct,
        'badge_name': badge[:120],
        'requires_practical_signoff': bool(data.get('requires_practical_signoff', True)),
        'is_mandatory_safety': bool(data.get('is_mandatory_safety', False)),
    }


def validate_signoff_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    lab_score = float(data.get('lab_score_pct') or 0.0)
    if lab_score < 0.0 or lab_score > 100.0:
        raise AcademyOpsError("lab_score_pct must be between 0 and 100")
    safety_passed = bool(data.get('safety_checklist_passed', True))
    return {
        'lab_score_pct': lab_score,
        'safety_checklist_passed': safety_passed,
        'remarks': str(data.get('remarks') or '').strip() or None,
    }


def validate_toolkit_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    asset_tag = str(data.get('asset_tag') or '').strip().upper()
    tool_type = str(data.get('tool_type') or '').strip().upper()
    brand_model = str(data.get('brand_model') or '').strip()
    serial = str(data.get('serial_number') or '').strip().upper()
    if len(asset_tag) < 3 or len(brand_model) < 3 or len(serial) < 3:
        raise AcademyOpsError("asset_tag, brand_model, and serial_number are required")
    if tool_type not in TOOL_TYPES:
        raise AcademyOpsError(f"tool_type must be one of {TOOL_TYPES}")

    interval_days = int(data.get('calibration_interval_days') or 180)
    if interval_days < 30 or interval_days > 730:
        raise AcademyOpsError("calibration_interval_days must be between 30 and 730")

    last_cal = parse_iso_date(data['last_calibrated_on'], 'last_calibrated_on') if data.get('last_calibrated_on') else None

    return {
        'asset_tag': asset_tag[:48],
        'tool_type': tool_type,
        'brand_model': brand_model[:120],
        'serial_number': serial[:80],
        'requires_calibration': bool(data.get('requires_calibration', True)),
        'calibration_interval_days': interval_days,
        'last_calibrated_on': last_cal,
    }


def validate_calibration_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    lab = str(data.get('calibrated_by_lab') or '').strip()
    cert = str(data.get('certificate_number') or '').strip().upper()
    if len(lab) < 2 or len(cert) < 3:
        raise AcademyOpsError("calibrated_by_lab and certificate_number are required")

    calibrated_on = parse_iso_date(data.get('calibrated_on') or date.today().isoformat(), 'calibrated_on')
    drift = float(data.get('drift_deviation_pct') or 0.0)
    if drift < 0.0 or drift > 50.0:
        raise AcademyOpsError("drift_deviation_pct must be between 0 and 50")

    return {
        'calibrated_by_lab': lab[:120],
        'certificate_number': cert[:80],
        'calibrated_on': calibrated_on,
        'drift_deviation_pct': drift,
        'passed': bool(data.get('passed', drift <= 2.5)),
    }
