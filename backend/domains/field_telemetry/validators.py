"""
FIXCONNECT - Field Telemetry Validators, Coordinate Bounds & Safety Checklist Rules
"""

import math
import re
from typing import Any, Dict, List, Optional, Tuple

from backend.domains.field_telemetry.models import (
    CHECKIN_STAGES,
    EARTHING_STATUSES,
    TRAFFIC_BANDS,
)

# India national bounding box (lat, lon)
INDIA_LAT_MIN = 6.5
INDIA_LAT_MAX = 37.5
INDIA_LON_MIN = 68.0
INDIA_LON_MAX = 97.5

# Vijayawada Metro & Capital Region (VMC + Tadepalli + Gannavaram + Mangalagiri)
VIJAYAWADA_LAT_MIN = 16.35
VIJAYAWADA_LAT_MAX = 16.70
VIJAYAWADA_LON_MIN = 80.45
VIJAYAWADA_LON_MAX = 80.90

# Safety Electrical Thresholds (IS / CEA single-phase residential norms)
SAFE_LINE_VOLTAGE_MIN_V = 195.0
SAFE_LINE_VOLTAGE_MAX_V = 255.0
SAFE_NEUTRAL_EARTH_MAX_V = 5.0
SAFE_LEAKAGE_CURRENT_MAX_MA = 30.0

ZONE_CODE_RE = re.compile(r'^[A-Z0-9][A-Z0-9_-]{2,63}$')
BOOKING_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{1,31}$')

ALLOWED_STAGE_TRANSITIONS: Dict[Optional[str], Tuple[str, ...]] = {
    None: ('DISPATCHED', 'EN_ROUTE', 'GEOFENCE_ENTERED', 'ON_SITE_ARRIVED'),
    'DISPATCHED': ('DISPATCHED', 'EN_ROUTE', 'GEOFENCE_ENTERED', 'ON_SITE_ARRIVED'),
    'EN_ROUTE': ('EN_ROUTE', 'GEOFENCE_ENTERED', 'ON_SITE_ARRIVED'),
    'GEOFENCE_ENTERED': ('GEOFENCE_ENTERED', 'ON_SITE_ARRIVED', 'WORK_STARTED'),
    'ON_SITE_ARRIVED': ('ON_SITE_ARRIVED', 'WORK_STARTED', 'COMPLETED'),
    'WORK_STARTED': ('WORK_STARTED', 'COMPLETED'),
    'COMPLETED': (),
}


class FieldTelemetryError(Exception):
    """Base domain exception for field telemetry validation, lookup, and state errors."""

    status_code = 400

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class FieldTelemetryValidationError(FieldTelemetryError):
    status_code = 400


class FieldTelemetryNotFoundError(FieldTelemetryError):
    status_code = 404


class FieldTelemetryConflictError(FieldTelemetryError):
    status_code = 409


def _parse_finite_float(raw: Any, field: str) -> float:
    if isinstance(raw, bool) or raw is None or (isinstance(raw, str) and raw.strip() == ''):
        raise FieldTelemetryValidationError(f"{field} is required and must be a finite number.")
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise FieldTelemetryValidationError(f"{field} must be a valid number.") from exc
    if not math.isfinite(val):
        raise FieldTelemetryValidationError(f"{field} must be finite.")
    return val


def _parse_int_range(
    raw: Any,
    field: str,
    min_val: int,
    max_val: int,
    default: Optional[int] = None,
) -> int:
    if raw is None or (isinstance(raw, str) and raw.strip() == ''):
        if default is not None:
            return default
        raise FieldTelemetryValidationError(f"{field} is required.")
    if isinstance(raw, bool):
        raise FieldTelemetryValidationError(f"{field} must be an integer.")
    try:
        if isinstance(raw, float) and not raw.is_integer():
            raise ValueError("non-integer")
        val = int(str(raw).strip())
    except (TypeError, ValueError) as exc:
        raise FieldTelemetryValidationError(f"{field} must be an integer.") from exc
    if val < min_val or val > max_val:
        raise FieldTelemetryValidationError(f"{field} must be between {min_val} and {max_val}.")
    return val


def _parse_strict_bool(raw: Any, field: str, default: Optional[bool] = None) -> bool:
    if raw is None:
        if default is not None:
            return default
        raise FieldTelemetryValidationError(f"{field} is required and must be a boolean.")
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        norm = raw.strip().lower()
        if norm in ('true', '1', 'yes'):
            return True
        if norm in ('false', '0', 'no'):
            return False
    raise FieldTelemetryValidationError(f"{field} must be a boolean.")


def validate_coordinates(
    latitude: Any,
    longitude: Any,
    city: Optional[str] = 'Vijayawada',
    strict_vijayawada: bool = False,
    prefix: str = '',
) -> Tuple[float, float]:
    """
    Validates coordinates against India bounds and optionally Vijayawada metro bounds.
    When strict_vijayawada=True or city is 'Vijayawada', enforces Vijayawada metro box.
    """
    lat_label = f"{prefix}latitude" if prefix else "latitude"
    lon_label = f"{prefix}longitude" if prefix else "longitude"
    lat = _parse_finite_float(latitude, lat_label)
    lon = _parse_finite_float(longitude, lon_label)

    if not (INDIA_LAT_MIN <= lat <= INDIA_LAT_MAX and INDIA_LON_MIN <= lon <= INDIA_LON_MAX):
        raise FieldTelemetryValidationError(
            f"Coordinates ({lat}, {lon}) fall outside India operational bounds "
            f"[{INDIA_LAT_MIN}..{INDIA_LAT_MAX}, {INDIA_LON_MIN}..{INDIA_LON_MAX}]."
        )

    city_norm = str(city or '').strip().lower()
    if strict_vijayawada or city_norm == 'vijayawada':
        if not (
            VIJAYAWADA_LAT_MIN <= lat <= VIJAYAWADA_LAT_MAX
            and VIJAYAWADA_LON_MIN <= lon <= VIJAYAWADA_LON_MAX
        ):
            raise FieldTelemetryValidationError(
                f"Coordinates ({lat}, {lon}) fall outside Vijayawada metro bounds "
                f"[{VIJAYAWADA_LAT_MIN}..{VIJAYAWADA_LAT_MAX}, "
                f"{VIJAYAWADA_LON_MIN}..{VIJAYAWADA_LON_MAX}]."
            )

    return round(lat, 6), round(lon, 6)


def validate_stage_transition(current_stage: Optional[str], next_stage: str) -> str:
    """Enforces sequential field check-in stage transitions."""
    norm_next = str(next_stage or '').strip().upper()
    if norm_next not in CHECKIN_STAGES:
        raise FieldTelemetryValidationError(
            f"Invalid checkin_stage '{next_stage}'. Allowed: {', '.join(CHECKIN_STAGES)}."
        )
    norm_curr = str(current_stage).strip().upper() if current_stage else None
    if norm_curr not in ALLOWED_STAGE_TRANSITIONS:
        raise FieldTelemetryConflictError(f"Unknown prior check-in stage '{norm_curr}'.")

    allowed = ALLOWED_STAGE_TRANSITIONS[norm_curr]
    if norm_next not in allowed:
        raise FieldTelemetryConflictError(
            f"Cannot transition check-in stage from '{norm_curr or 'INITIAL'}' to '{norm_next}'."
        )
    return norm_next


def validate_booking_id(raw: Any) -> str:
    cleaned = str(raw or '').strip()
    if not BOOKING_ID_RE.match(cleaned):
        raise FieldTelemetryValidationError(
            "booking_id must be 2-32 alphanumeric, underscore, or hyphen characters."
        )
    return cleaned


def validate_zone_create_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise FieldTelemetryValidationError("Invalid JSON payload.")

    zone_code = str(data.get('zone_code') or '').strip().upper()
    if not ZONE_CODE_RE.match(zone_code):
        raise FieldTelemetryValidationError(
            "zone_code must be 3-64 characters of uppercase letters, digits, '_' or '-'."
        )

    zone_name = str(data.get('zone_name') or '').strip()
    if len(zone_name) < 3 or len(zone_name) > 140:
        raise FieldTelemetryValidationError("zone_name must be between 3 and 140 characters.")

    city = str(data.get('city') or 'Vijayawada').strip()
    if len(city) < 2 or len(city) > 80:
        raise FieldTelemetryValidationError("city must be between 2 and 80 characters.")

    ward_code = str(data.get('ward_code') or '').strip() or None
    if ward_code and len(ward_code) > 32:
        raise FieldTelemetryValidationError("ward_code cannot exceed 32 characters.")

    center_lat, center_lon = validate_coordinates(
        data.get('center_lat'),
        data.get('center_lon'),
        city=city,
        strict_vijayawada=(city.lower() == 'vijayawada'),
        prefix='center_',
    )
    # Wait: _parse_finite_float uses prefix+'latitude' if we didn't handle center_lat/center_lon names cleanly,
    # let's keep explicit coordinate checks and pass already valid floats cleanly.
    radius_meters = _parse_int_range(data.get('radius_meters'), 'radius_meters', 50, 15000, default=500)
    sla_arrival_minutes = _parse_int_range(
        data.get('sla_arrival_minutes'),
        'sla_arrival_minutes',
        10,
        240,
        default=35,
    )

    traffic_band = str(data.get('default_traffic_band') or 'MIDDAY').strip().upper()
    if traffic_band not in TRAFFIC_BANDS:
        raise FieldTelemetryValidationError(
            f"default_traffic_band must be one of {TRAFFIC_BANDS}."
        )

    mult_raw = data.get('congestion_multiplier', 1.15)
    congestion_multiplier = _parse_finite_float(mult_raw, 'congestion_multiplier')
    if congestion_multiplier < 0.8 or congestion_multiplier > 3.0:
        raise FieldTelemetryValidationError("congestion_multiplier must be between 0.8 and 3.0.")

    active = _parse_strict_bool(data.get('active', True), 'active', default=True)

    return {
        'zone_code': zone_code,
        'zone_name': zone_name,
        'city': city,
        'ward_code': ward_code,
        'center_lat': center_lat,
        'center_lon': center_lon,
        'radius_meters': radius_meters,
        'sla_arrival_minutes': sla_arrival_minutes,
        'default_traffic_band': traffic_band,
        'congestion_multiplier': round(congestion_multiplier, 3),
        'active': active,
    }


def validate_zone_update_payload(data: Dict[str, Any], existing_city: str) -> Dict[str, Any]:
    if not isinstance(data, dict) or not data:
        raise FieldTelemetryValidationError("Update payload cannot be empty.")

    cleaned: Dict[str, Any] = {}
    if 'zone_name' in data:
        name = str(data.get('zone_name') or '').strip()
        if len(name) < 3 or len(name) > 140:
            raise FieldTelemetryValidationError("zone_name must be between 3 and 140 characters.")
        cleaned['zone_name'] = name

    target_city = existing_city
    if 'city' in data:
        city = str(data.get('city') or '').strip()
        if len(city) < 2 or len(city) > 80:
            raise FieldTelemetryValidationError("city must be between 2 and 80 characters.")
        cleaned['city'] = city
        target_city = city

    if 'ward_code' in data:
        wc = str(data.get('ward_code') or '').strip() or None
        if wc and len(wc) > 32:
            raise FieldTelemetryValidationError("ward_code cannot exceed 32 characters.")
        cleaned['ward_code'] = wc

    if 'center_lat' in data or 'center_lon' in data:
        if 'center_lat' not in data or 'center_lon' not in data:
            raise FieldTelemetryValidationError("Both center_lat and center_lon must be provided together.")
        lat, lon = validate_coordinates(
            data.get('center_lat'),
            data.get('center_lon'),
            city=target_city,
            strict_vijayawada=(target_city.lower() == 'vijayawada'),
        )
        cleaned['center_lat'] = lat
        cleaned['center_lon'] = lon

    if 'radius_meters' in data:
        cleaned['radius_meters'] = _parse_int_range(data.get('radius_meters'), 'radius_meters', 50, 15000)

    if 'sla_arrival_minutes' in data:
        cleaned['sla_arrival_minutes'] = _parse_int_range(
            data.get('sla_arrival_minutes'),
            'sla_arrival_minutes',
            10,
            240,
        )

    if 'default_traffic_band' in data:
        tb = str(data.get('default_traffic_band') or '').strip().upper()
        if tb not in TRAFFIC_BANDS:
            raise FieldTelemetryValidationError(f"default_traffic_band must be one of {TRAFFIC_BANDS}.")
        cleaned['default_traffic_band'] = tb

    if 'congestion_multiplier' in data:
        cm = _parse_finite_float(data.get('congestion_multiplier'), 'congestion_multiplier')
        if cm < 0.8 or cm > 3.0:
            raise FieldTelemetryValidationError("congestion_multiplier must be between 0.8 and 3.0.")
        cleaned['congestion_multiplier'] = round(cm, 3)

    if 'active' in data:
        cleaned['active'] = _parse_strict_bool(data.get('active'), 'active')

    return cleaned


def validate_checkin_ping_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise FieldTelemetryValidationError("Invalid JSON payload.")

    booking_id = validate_booking_id(data.get('booking_id'))
    city = str(data.get('city') or 'Vijayawada').strip()
    strict_vja = bool(data.get('strict_vijayawada', city.lower() == 'vijayawada'))

    lat, lon = validate_coordinates(
        data.get('latitude'),
        data.get('longitude'),
        city=city,
        strict_vijayawada=strict_vja,
    )

    target_lat = data.get('target_lat')
    target_lon = data.get('target_lon')
    parsed_target: Optional[Tuple[float, float]] = None
    if target_lat is not None or target_lon is not None:
        if target_lat is None or target_lon is None:
            raise FieldTelemetryValidationError("Both target_lat and target_lon must be provided together.")
        parsed_target = validate_coordinates(
            target_lat,
            target_lon,
            city=city,
            strict_vijayawada=strict_vja,
            prefix='target_',
        )

    stage = str(data.get('checkin_stage') or 'EN_ROUTE').strip().upper()
    if stage not in CHECKIN_STAGES:
        raise FieldTelemetryValidationError(
            f"checkin_stage must be one of {CHECKIN_STAGES}."
        )

    speed_kmh = _parse_finite_float(data.get('speed_kmh', 0.0), 'speed_kmh')
    if speed_kmh < 0.0 or speed_kmh > 180.0:
        raise FieldTelemetryValidationError("speed_kmh must be between 0 and 180.")

    accuracy_meters = _parse_finite_float(data.get('accuracy_meters', 15.0), 'accuracy_meters')
    if accuracy_meters < 1.0 or accuracy_meters > 2000.0:
        raise FieldTelemetryValidationError("accuracy_meters must be between 1 and 2000.")

    traffic_band = data.get('traffic_band')
    if traffic_band is not None and str(traffic_band).strip() != '':
        tb = str(traffic_band).strip().upper()
        if tb not in TRAFFIC_BANDS:
            raise FieldTelemetryValidationError(f"traffic_band must be one of {TRAFFIC_BANDS}.")
        traffic_band = tb
    else:
        traffic_band = None

    zone_id = data.get('zone_id')
    if zone_id is not None and str(zone_id).strip() != '':
        zone_id = _parse_int_range(zone_id, 'zone_id', 1, 10_000_000)
    else:
        zone_id = None

    notes = str(data.get('notes') or '').strip() or None
    if notes and len(notes) > 1000:
        raise FieldTelemetryValidationError("notes cannot exceed 1000 characters.")

    return {
        'booking_id': booking_id,
        'city': city,
        'latitude': lat,
        'longitude': lon,
        'target_lat': parsed_target[0] if parsed_target else None,
        'target_lon': parsed_target[1] if parsed_target else None,
        'checkin_stage': stage,
        'speed_kmh': round(speed_kmh, 2),
        'accuracy_meters': round(accuracy_meters, 2),
        'traffic_band': traffic_band,
        'zone_id': zone_id,
        'notes': notes,
    }


def evaluate_safety_checklist(
    line_voltage_v: float,
    neutral_earth_voltage_v: float,
    earthing_status: str,
    mcb_isolated: bool,
    ppe_insulated_gloves: bool,
    ppe_dielectric_boots: bool,
    leakage_current_ma: float = 0.0,
    refrigerant_leak_check_ok: bool = True,
) -> Dict[str, Any]:
    """
    Deterministic evaluation of mandatory pre-repair safety parameters.
    Checks AC line voltage band, neutral-earth voltage, earthing continuity,
    MCB isolation, PPE compliance, leakage current, and refrigerant containment.
    """
    failures: List[str] = []
    checks_total = 8
    checks_passed = 0

    if SAFE_LINE_VOLTAGE_MIN_V <= line_voltage_v <= SAFE_LINE_VOLTAGE_MAX_V:
        checks_passed += 1
    else:
        failures.append(
            f"Line voltage {line_voltage_v}V outside safe window "
            f"({SAFE_LINE_VOLTAGE_MIN_V}V-{SAFE_LINE_VOLTAGE_MAX_V}V)"
        )

    if neutral_earth_voltage_v <= SAFE_NEUTRAL_EARTH_MAX_V:
        checks_passed += 1
    else:
        failures.append(
            f"Neutral-to-earth voltage {neutral_earth_voltage_v}V exceeds {SAFE_NEUTRAL_EARTH_MAX_V}V limit"
        )

    if earthing_status == 'PROPER':
        checks_passed += 1
    else:
        failures.append(f"Earthing fault detected: {earthing_status}")

    if mcb_isolated:
        checks_passed += 1
    else:
        failures.append("MCB / mains power isolation not confirmed")

    if ppe_insulated_gloves:
        checks_passed += 1
    else:
        failures.append("1000V insulated gloves PPE not verified")

    if ppe_dielectric_boots:
        checks_passed += 1
    else:
        failures.append("Dielectric safety boots PPE not verified")

    if leakage_current_ma <= SAFE_LEAKAGE_CURRENT_MAX_MA:
        checks_passed += 1
    else:
        failures.append(
            f"Chassis leakage current {leakage_current_ma}mA exceeds {SAFE_LEAKAGE_CURRENT_MAX_MA}mA RCD trip threshold"
        )

    if refrigerant_leak_check_ok:
        checks_passed += 1
    else:
        failures.append("Refrigerant or gas leak containment check failed")

    safety_score_pct = round((checks_passed / checks_total) * 100.0, 2)
    passed = len(failures) == 0
    return {
        'passed': passed,
        'safety_score_pct': safety_score_pct,
        'checks_passed': checks_passed,
        'checks_total': checks_total,
        'failure_reasons': failures,
    }


def validate_safety_checklist_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise FieldTelemetryValidationError("Invalid JSON payload.")

    booking_id = validate_booking_id(data.get('booking_id'))
    appliance_category = str(data.get('appliance_category') or 'GENERAL').strip().upper()
    if len(appliance_category) > 64:
        raise FieldTelemetryValidationError("appliance_category cannot exceed 64 characters.")

    line_voltage_v = _parse_finite_float(data.get('line_voltage_v'), 'line_voltage_v')
    if line_voltage_v < 0.0 or line_voltage_v > 500.0:
        raise FieldTelemetryValidationError("line_voltage_v must be between 0 and 500 V.")

    neutral_earth_voltage_v = _parse_finite_float(
        data.get('neutral_earth_voltage_v'),
        'neutral_earth_voltage_v',
    )
    if neutral_earth_voltage_v < 0.0 or neutral_earth_voltage_v > 250.0:
        raise FieldTelemetryValidationError("neutral_earth_voltage_v must be between 0 and 250 V.")

    earthing_status = str(data.get('earthing_status') or '').strip().upper()
    if earthing_status not in EARTHING_STATUSES:
        raise FieldTelemetryValidationError(
            f"earthing_status must be one of {EARTHING_STATUSES}."
        )

    mcb_isolated = _parse_strict_bool(data.get('mcb_isolated'), 'mcb_isolated')
    ppe_insulated_gloves = _parse_strict_bool(
        data.get('ppe_insulated_gloves'),
        'ppe_insulated_gloves',
    )
    ppe_dielectric_boots = _parse_strict_bool(
        data.get('ppe_dielectric_boots'),
        'ppe_dielectric_boots',
    )

    leakage_current_ma = _parse_finite_float(
        data.get('leakage_current_ma', 0.0),
        'leakage_current_ma',
    )
    if leakage_current_ma < 0.0 or leakage_current_ma > 500.0:
        raise FieldTelemetryValidationError("leakage_current_ma must be between 0 and 500 mA.")

    refrigerant_leak_check_ok = _parse_strict_bool(
        data.get('refrigerant_leak_check_ok', True),
        'refrigerant_leak_check_ok',
        default=True,
    )

    zone_id = data.get('zone_id')
    if zone_id is not None and str(zone_id).strip() != '':
        zone_id = _parse_int_range(zone_id, 'zone_id', 1, 10_000_000)
    else:
        zone_id = None

    technician_notes = str(data.get('technician_notes') or '').strip() or None
    if technician_notes and len(technician_notes) > 1000:
        raise FieldTelemetryValidationError("technician_notes cannot exceed 1000 characters.")

    eval_res = evaluate_safety_checklist(
        line_voltage_v=line_voltage_v,
        neutral_earth_voltage_v=neutral_earth_voltage_v,
        earthing_status=earthing_status,
        mcb_isolated=mcb_isolated,
        ppe_insulated_gloves=ppe_insulated_gloves,
        ppe_dielectric_boots=ppe_dielectric_boots,
        leakage_current_ma=leakage_current_ma,
        refrigerant_leak_check_ok=refrigerant_leak_check_ok,
    )

    return {
        'booking_id': booking_id,
        'zone_id': zone_id,
        'appliance_category': appliance_category,
        'line_voltage_v': round(line_voltage_v, 2),
        'neutral_earth_voltage_v': round(neutral_earth_voltage_v, 2),
        'earthing_status': earthing_status,
        'mcb_isolated': mcb_isolated,
        'ppe_insulated_gloves': ppe_insulated_gloves,
        'ppe_dielectric_boots': ppe_dielectric_boots,
        'leakage_current_ma': round(leakage_current_ma, 2),
        'refrigerant_leak_check_ok': refrigerant_leak_check_ok,
        'technician_notes': technician_notes,
        'evaluation': eval_res,
    }


def validate_safety_audit_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise FieldTelemetryValidationError("Invalid JSON payload.")
    decision = str(data.get('decision') or '').strip().upper()
    if decision not in ('APPROVED', 'REJECTED'):
        raise FieldTelemetryValidationError("decision must be 'APPROVED' or 'REJECTED'.")
    audit_notes = str(data.get('audit_notes') or '').strip()
    if len(audit_notes) < 3 or len(audit_notes) > 1000:
        raise FieldTelemetryValidationError("audit_notes must be between 3 and 1000 characters.")
    return {
        'decision': decision,
        'audit_notes': audit_notes,
    }
