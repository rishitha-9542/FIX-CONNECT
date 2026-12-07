"""
FIXCONNECT - Branch Operations Domain Validators
Provides typed domain exceptions, Indian GSTIN regex + Mod-36 checksum/state validation,
6-digit PIN validation, geo bounds checking, and state transition matrices.
"""

from datetime import datetime
from decimal import Decimal, InvalidOperation
import json
import re


class BranchValidationError(ValueError):
    """Raised when branch input fields fail format or range validation (HTTP 400)."""


class BranchStateError(ValueError):
    """Raised when an invalid workflow state transition is attempted (HTTP 400/409)."""


class BranchConflictError(ValueError):
    """Raised when uniqueness, allocation, or bay capacity constraints conflict (HTTP 409)."""


GSTIN_ALPHABET = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
GSTIN_REGEX = re.compile(r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$')
PINCODE_REGEX = re.compile(r'^[1-9][0-9]{5}$')
BRANCH_CODE_REGEX = re.compile(r'^[A-Z0-9][A-Z0-9_-]{2,31}$')
PERIOD_MONTH_REGEX = re.compile(r'^[0-9]{4}-(0[1-9]|1[0-2])$')
WINDOW_DATE_REGEX = re.compile(r'^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$')

VALID_GST_STATE_CODES = {
    f'{i:02d}' for i in range(1, 39)
} | {'97', '99'}

STATE_ALPHA_TO_GST = {
    'JK': '01', 'HP': '02', 'PB': '03', 'CH': '04', 'UK': '05', 'UT': '05',
    'HR': '06', 'DL': '07', 'RJ': '08', 'UP': '09', 'BR': '10', 'SK': '11',
    'AR': '12', 'NL': '13', 'MN': '14', 'MZ': '15', 'TR': '16', 'ML': '17',
    'AS': '18', 'WB': '19', 'JH': '20', 'OR': '21', 'OD': '21', 'CG': '22',
    'CT': '22', 'MP': '23', 'GJ': '24', 'DD': '26', 'MH': '27', 'KA': '29',
    'GA': '30', 'LD': '31', 'KL': '32', 'TN': '33', 'PY': '34', 'AN': '35',
    'TS': '36', 'TG': '36', 'AP': '37', 'LA': '38',
}

BRANCH_TYPES = {'COMPANY_HUB', 'FRANCHISE', 'EXPRESS_KIOSK'}
BRANCH_STATUSES = {'ONBOARDING', 'ACTIVE', 'SUSPENDED', 'CLOSED'}
STAFF_ROLES = {'LEAD_TECH', 'SENIOR_TECH', 'FIELD_TECH'}
SHIFT_WINDOWS = {'MORNING', 'AFTERNOON', 'FULL_DAY'}
CAPACITY_SLOTS = {'MORNING', 'AFTERNOON', 'EVENING'}
ESCALATION_PRIORITIES = {'NORMAL', 'HIGH', 'CRITICAL'}

BRANCH_STATUS_TRANSITIONS = {
    'ONBOARDING': {'ACTIVE', 'CLOSED'},
    'ACTIVE': {'SUSPENDED', 'CLOSED'},
    'SUSPENDED': {'ACTIVE', 'CLOSED'},
    'CLOSED': set(),
}

SETTLEMENT_STATUS_TRANSITIONS = {
    'DRAFT': {'APPROVED', 'DISPUTED'},
    'APPROVED': {'SETTLED', 'DISPUTED'},
    'DISPUTED': {'DRAFT', 'APPROVED'},
    'SETTLED': set(),
}

ESCALATION_STATUS_TRANSITIONS = {
    'REQUESTED': {'ACCEPTED', 'REJECTED'},
    'ACCEPTED': {'COMPLETED'},
    'REJECTED': set(),
    'COMPLETED': set(),
}


def compute_gstin_check_char(gstin_prefix_14: str) -> str:
    """Computes the official GSTN Mod-36 checksum character for the first 14 GSTIN characters."""
    prefix = (gstin_prefix_14 or '').strip().upper()
    if len(prefix) != 14:
        raise BranchValidationError("GSTIN prefix must be exactly 14 characters to compute checksum.")

    total = 0
    for idx, ch in enumerate(prefix):
        if ch not in GSTIN_ALPHABET:
            raise BranchValidationError(f"Invalid character '{ch}' in GSTIN.")
        code_point = GSTIN_ALPHABET.index(ch)
        factor = 1 if idx % 2 == 0 else 2
        product = code_point * factor
        total += (product // 36) + (product % 36)

    check_code_point = (36 - (total % 36)) % 36
    return GSTIN_ALPHABET[check_code_point]


def normalize_state_code(state_code: str) -> str:
    """Normalizes a 2-digit numeric GST state code or 2-letter state abbreviation."""
    raw = (state_code or '').strip().upper()
    if not raw:
        raise BranchValidationError("state_code is required.")
    if raw in STATE_ALPHA_TO_GST:
        return STATE_ALPHA_TO_GST[raw]
    if raw in VALID_GST_STATE_CODES:
        return raw
    raise BranchValidationError(
        f"Invalid state_code '{state_code}'. Expected 2-digit Indian GST state code (e.g. '37') or standard code (e.g. 'AP')."
    )


def validate_gstin(gstin: str, state_code: str | None = None) -> str:
    """Validates Indian 15-char GSTIN structure, state code, and Mod-36 check digit."""
    normalized = (gstin or '').strip().upper()
    if not GSTIN_REGEX.match(normalized):
        raise BranchValidationError(
            "Invalid GSTIN format. Expected 15-character Indian GSTIN (e.g., 37AABCU9603R1ZV)."
        )

    gst_state = normalized[:2]
    if gst_state not in VALID_GST_STATE_CODES:
        raise BranchValidationError(f"Invalid GSTIN state prefix '{gst_state}'.")

    expected_check = compute_gstin_check_char(normalized[:14])
    if normalized[14] != expected_check:
        raise BranchValidationError(
            f"GSTIN checksum mismatch: expected check digit '{expected_check}', got '{normalized[14]}'."
        )

    if state_code is not None:
        expected_state = normalize_state_code(state_code)
        if gst_state != expected_state:
            raise BranchValidationError(
                f"GSTIN state prefix '{gst_state}' does not match branch state_code '{expected_state}'."
            )

    return normalized


def validate_pincode(pincode: str) -> str:
    """Validates a 6-digit Indian postal PIN code (100000-999999)."""
    normalized = str(pincode or '').strip()
    if not PINCODE_REGEX.match(normalized):
        raise BranchValidationError("Invalid PIN code. Must be a 6-digit Indian PIN starting with 1-9.")
    return normalized


def validate_geo_coordinates(latitude, longitude) -> tuple[Decimal, Decimal]:
    """Validates latitude/longitude within WGS84 and India operational bounding box."""
    try:
        lat = Decimal(str(latitude))
        lon = Decimal(str(longitude))
    except (InvalidOperation, TypeError, ValueError):
        raise BranchValidationError("Latitude and longitude must be valid numeric coordinates.")

    if not lat.is_finite() or not lon.is_finite():
        raise BranchValidationError("Latitude and longitude must be finite numbers.")

    if lat < Decimal('-90') or lat > Decimal('90') or lon < Decimal('-180') or lon > Decimal('180'):
        raise BranchValidationError("Coordinates are outside valid WGS84 range.")

    if lat < Decimal('6.0') or lat > Decimal('38.0') or lon < Decimal('68.0') or lon > Decimal('98.0'):
        raise BranchValidationError(
            "Coordinates must fall within India operational bounds (lat 6.0..38.0, lon 68.0..98.0)."
        )

    return lat.quantize(Decimal('0.0000001')), lon.quantize(Decimal('0.0000001'))


def validate_branch_code(branch_code: str) -> str:
    """Validates and normalizes branch_code (uppercase alphanumeric, hyphen, underscore)."""
    normalized = (branch_code or '').strip().upper()
    if not BRANCH_CODE_REGEX.match(normalized):
        raise BranchValidationError(
            "branch_code must be 3-32 characters (A-Z, 0-9, '-' or '_')."
        )
    return normalized


def validate_branch_type(branch_type: str) -> str:
    normalized = (branch_type or 'FRANCHISE').strip().upper()
    if normalized not in BRANCH_TYPES:
        raise BranchValidationError(f"Invalid branch_type '{branch_type}'. Must be one of {sorted(BRANCH_TYPES)}.")
    return normalized


def validate_branch_status_transition(current_status: str, next_status: str) -> str:
    """Enforces the ServiceBranch status transition matrix."""
    cur = (current_status or '').strip().upper()
    nxt = (next_status or '').strip().upper()
    if nxt not in BRANCH_STATUSES:
        raise BranchValidationError(f"Unknown branch status '{next_status}'.")
    if cur not in BRANCH_STATUS_TRANSITIONS:
        raise BranchStateError(f"Unknown current branch status '{current_status}'.")
    if cur == nxt:
        raise BranchStateError(f"Branch is already in '{cur}' status.")
    allowed = BRANCH_STATUS_TRANSITIONS[cur]
    if nxt not in allowed:
        raise BranchStateError(
            f"Invalid branch status transition from '{cur}' to '{nxt}'. Allowed: {sorted(allowed)}."
        )
    return nxt


def validate_settlement_status_transition(current_status: str, next_status: str) -> str:
    cur = (current_status or '').strip().upper()
    nxt = (next_status or '').strip().upper()
    if cur not in SETTLEMENT_STATUS_TRANSITIONS:
        raise BranchStateError(f"Unknown settlement status '{current_status}'.")
    allowed = SETTLEMENT_STATUS_TRANSITIONS[cur]
    if nxt not in allowed:
        raise BranchStateError(
            f"Invalid settlement status transition from '{cur}' to '{nxt}'. Allowed: {sorted(allowed)}."
        )
    return nxt


def validate_escalation_status_transition(current_status: str, next_status: str) -> str:
    cur = (current_status or '').strip().upper()
    nxt = (next_status or '').strip().upper()
    if cur not in ESCALATION_STATUS_TRANSITIONS:
        raise BranchStateError(f"Unknown escalation status '{current_status}'.")
    allowed = ESCALATION_STATUS_TRANSITIONS[cur]
    if nxt not in allowed:
        raise BranchStateError(
            f"Invalid escalation transition from '{cur}' to '{nxt}'. Allowed: {sorted(allowed)}."
        )
    return nxt


def validate_period_month(period_month: str) -> str:
    normalized = (period_month or '').strip()
    if not PERIOD_MONTH_REGEX.match(normalized):
        raise BranchValidationError("period_month must follow YYYY-MM format (e.g. 2026-11).")
    return normalized


def validate_window_date(window_date: str) -> str:
    normalized = (window_date or '').strip()
    if not WINDOW_DATE_REGEX.match(normalized):
        raise BranchValidationError("window_date must follow YYYY-MM-DD format.")
    try:
        datetime.strptime(normalized, '%Y-%m-%d')
    except ValueError:
        raise BranchValidationError(f"window_date '{normalized}' is not a valid calendar date.")
    return normalized


def validate_slot_name(slot_name: str) -> str:
    normalized = (slot_name or '').strip().upper()
    if normalized not in CAPACITY_SLOTS:
        raise BranchValidationError(f"slot_name must be one of {sorted(CAPACITY_SLOTS)}.")
    return normalized


def validate_role_title(role_title: str) -> str:
    normalized = (role_title or 'FIELD_TECH').strip().upper()
    if normalized not in STAFF_ROLES:
        raise BranchValidationError(f"role_title must be one of {sorted(STAFF_ROLES)}.")
    return normalized


def validate_shift_window(shift_window: str) -> str:
    normalized = (shift_window or 'FULL_DAY').strip().upper()
    if normalized not in SHIFT_WINDOWS:
        raise BranchValidationError(f"shift_window must be one of {sorted(SHIFT_WINDOWS)}.")
    return normalized


def validate_allocation_pct(value) -> int:
    try:
        pct = int(value)
    except (TypeError, ValueError):
        raise BranchValidationError("allocation_pct must be an integer between 1 and 100.")
    if pct < 1 or pct > 100:
        raise BranchValidationError("allocation_pct must be between 1 and 100.")
    return pct


def validate_percentage(value, field_name: str, min_val: Decimal = Decimal('0'), max_val: Decimal = Decimal('100')) -> Decimal:
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise BranchValidationError(f"{field_name} must be a valid decimal percentage.")
    if not dec.is_finite() or dec < min_val or dec > max_val:
        raise BranchValidationError(f"{field_name} must be between {min_val} and {max_val}.")
    return dec.quantize(Decimal('0.01'))


def validate_operating_hours(hours_input) -> str:
    """Validates and serializes operating hours dictionary or JSON string."""
    if hours_input is None:
        return json.dumps({"mon_sat": "08:30-20:30", "sun": "10:00-17:00"})
    if isinstance(hours_input, str):
        try:
            parsed = json.loads(hours_input)
        except ValueError:
            raise BranchValidationError("operating_hours_json must be valid JSON.")
    elif isinstance(hours_input, dict):
        parsed = hours_input
    else:
        raise BranchValidationError("operating_hours must be a JSON object or dict.")

    if not isinstance(parsed, dict) or not parsed:
        raise BranchValidationError("operating_hours must be a non-empty key/value mapping.")
    return json.dumps(parsed)


def validate_escalation_priority(priority: str) -> str:
    normalized = (priority or 'NORMAL').strip().upper()
    if normalized not in ESCALATION_PRIORITIES:
        raise BranchValidationError(f"priority must be one of {sorted(ESCALATION_PRIORITIES)}.")
    return normalized
