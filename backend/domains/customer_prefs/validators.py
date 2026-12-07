"""
FIXCONNECT - Customer Preferences Validators
Indian 6-digit PIN, 10-digit mobile, enum, and payload validation helpers.
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re

from backend.domains.customer_prefs.models import (
    ADDRESS_LABELS,
    DELEGATE_RELATIONSHIPS,
    PREFERRED_LANGUAGES,
    PREFERRED_SLOTS,
)

PINCODE_REGEX = re.compile(r'^[1-9][0-9]{5}$')
INDIAN_MOBILE_REGEX = re.compile(r'^(?:\+91)?([6-9][0-9]{9})$')
OTP_REGEX = re.compile(r'^[0-9]{6}$')


class CustomerPrefsError(Exception):
    status_code = 400

    def __init__(self, message: str, errors=None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.errors = errors
        if status_code is not None:
            self.status_code = status_code


class PrefsValidationError(CustomerPrefsError):
    status_code = 400


class PrefsPermissionError(CustomerPrefsError):
    status_code = 403


class PrefsNotFoundError(CustomerPrefsError):
    status_code = 404


class PrefsStateError(CustomerPrefsError):
    status_code = 409


def validate_indian_pincode(raw_pincode) -> str:
    """Validates a 6-digit Indian PIN code (first digit 1-9) and returns normalized string."""
    if raw_pincode is None:
        raise PrefsValidationError("pincode is required.")
    pin = re.sub(r'\s+', '', str(raw_pincode).strip())
    if not PINCODE_REGEX.match(pin):
        raise PrefsValidationError(
            "pincode must be a valid 6-digit Indian PIN code (e.g., 520010)."
        )
    return pin


def validate_indian_phone(raw_phone, field_name: str = 'phone') -> str:
    """
    Validates an Indian 10-digit mobile number (accepting optional +91 prefix and spaces/hyphens)
    and normalizes it to the canonical 10-digit string starting with 6-9.
    """
    if raw_phone is None:
        raise PrefsValidationError(f"{field_name} is required.")
    cleaned = re.sub(r'[\s\-()]', '', str(raw_phone).strip())
    match = INDIAN_MOBILE_REGEX.match(cleaned)
    if not match:
        raise PrefsValidationError(
            f"{field_name} must be a valid 10-digit Indian mobile number starting with 6-9."
        )
    return match.group(1)


def parse_bool_field(value, field_name: str, default: bool | None = None) -> bool:
    """Strict boolean parser for JSON payloads."""
    if value is None:
        if default is not None:
            return default
        raise PrefsValidationError(f"{field_name} must be a boolean.")
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        norm = value.strip().lower()
        if norm in ('true', '1', 'yes'):
            return True
        if norm in ('false', '0', 'no'):
            return False
    raise PrefsValidationError(f"{field_name} must be a boolean.")


def parse_decimal_inr(value, field_name: str = 'max_approval_limit_inr') -> Decimal:
    """Parses a finite non-negative Decimal rounded to 2 decimal places."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return Decimal('0.00')
    try:
        dec = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise PrefsValidationError(f"{field_name} must be a valid decimal amount.") from exc
    if not dec.is_finite() or dec < Decimal('0.00'):
        raise PrefsValidationError(f"{field_name} must be a non-negative amount.")
    return dec.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def validate_otp_code(raw_otp) -> str:
    """Validates a 6-digit numeric OTP verification code."""
    code = str(raw_otp or '').strip()
    if not OTP_REGEX.match(code):
        raise PrefsValidationError("otp_code must be a 6-digit numeric code.")
    return code


def _clean_text(value, field_name: str, min_len: int = 1, max_len: int = 255, required: bool = True) -> str | None:
    if value is None or str(value).strip() == '':
        if required:
            raise PrefsValidationError(f"{field_name} is required.")
        return None
    text = str(value).strip()
    if len(text) < min_len:
        raise PrefsValidationError(f"{field_name} must be at least {min_len} characters.")
    if len(text) > max_len:
        raise PrefsValidationError(f"{field_name} must not exceed {max_len} characters.")
    return text


def validate_address_payload(payload: dict, partial: bool = False) -> dict:
    """Validates create or update payload for CustomerSavedAddress."""
    if not isinstance(payload, dict):
        raise PrefsValidationError("JSON object payload is required.")

    cleaned = {}

    if not partial or 'label' in payload:
        label = str(payload.get('label') or 'HOME').strip().upper()
        if label not in ADDRESS_LABELS:
            raise PrefsValidationError(
                f"label must be one of: {', '.join(ADDRESS_LABELS)}."
            )
        cleaned['label'] = label

    if not partial or 'recipient_name' in payload:
        cleaned['recipient_name'] = _clean_text(
            payload.get('recipient_name'), 'recipient_name', min_len=2, max_len=120, required=True
        )

    if not partial or 'contact_phone' in payload:
        cleaned['contact_phone'] = validate_indian_phone(
            payload.get('contact_phone'), field_name='contact_phone'
        )

    if not partial or 'street_line' in payload:
        cleaned['street_line'] = _clean_text(
            payload.get('street_line'), 'street_line', min_len=5, max_len=255, required=True
        )

    if 'landmark' in payload or not partial:
        cleaned['landmark'] = _clean_text(
            payload.get('landmark'), 'landmark', min_len=1, max_len=160, required=False
        )

    if not partial or 'city' in payload:
        city_val = payload.get('city')
        if not partial and (city_val is None or str(city_val).strip() == ''):
            cleaned['city'] = 'Vijayawada'
        else:
            cleaned['city'] = _clean_text(
                city_val, 'city', min_len=2, max_len=100, required=True
            )

    if not partial or 'pincode' in payload:
        cleaned['pincode'] = validate_indian_pincode(payload.get('pincode'))

    if 'floor_and_lift_info' in payload or not partial:
        cleaned['floor_and_lift_info'] = _clean_text(
            payload.get('floor_and_lift_info'), 'floor_and_lift_info', min_len=1, max_len=160, required=False
        )

    if 'is_default' in payload:
        cleaned['is_default'] = parse_bool_field(payload.get('is_default'), 'is_default')
    elif not partial:
        cleaned['is_default'] = None  # Service decides first-address auto-default

    return cleaned


def validate_delegate_payload(payload: dict, partial: bool = False) -> dict:
    """Validates create or update payload for HouseholdDelegate."""
    if not isinstance(payload, dict):
        raise PrefsValidationError("JSON object payload is required.")

    cleaned = {}

    if not partial or 'full_name' in payload:
        cleaned['full_name'] = _clean_text(
            payload.get('full_name'), 'full_name', min_len=2, max_len=120, required=True
        )

    if not partial or 'relationship' in payload:
        rel = str(payload.get('relationship') or '').strip().upper()
        if rel not in DELEGATE_RELATIONSHIPS:
            raise PrefsValidationError(
                f"relationship must be one of: {', '.join(DELEGATE_RELATIONSHIPS)}."
            )
        cleaned['relationship'] = rel

    if not partial or 'phone' in payload:
        cleaned['phone'] = validate_indian_phone(payload.get('phone'), field_name='phone')

    if 'can_approve_estimates' in payload:
        cleaned['can_approve_estimates'] = parse_bool_field(
            payload.get('can_approve_estimates'), 'can_approve_estimates'
        )
    elif not partial:
        cleaned['can_approve_estimates'] = False

    if 'max_approval_limit_inr' in payload:
        cleaned['max_approval_limit_inr'] = parse_decimal_inr(
            payload.get('max_approval_limit_inr'), 'max_approval_limit_inr'
        )
    elif not partial:
        cleaned['max_approval_limit_inr'] = Decimal('0.00')

    if 'emergency_contact' in payload:
        cleaned['emergency_contact'] = parse_bool_field(
            payload.get('emergency_contact'), 'emergency_contact'
        )
    elif not partial:
        cleaned['emergency_contact'] = False

    if 'verified_otp_flag' in payload:
        cleaned['verified_otp_flag'] = parse_bool_field(
            payload.get('verified_otp_flag'), 'verified_otp_flag'
        )
    elif not partial:
        cleaned['verified_otp_flag'] = False

    return cleaned


def validate_template_payload(payload: dict, partial: bool = False) -> dict:
    """Validates create or update payload for BookingPreferenceTemplate."""
    if not isinstance(payload, dict):
        raise PrefsValidationError("JSON object payload is required.")

    cleaned = {}

    if not partial or 'template_name' in payload:
        cleaned['template_name'] = _clean_text(
            payload.get('template_name'), 'template_name', min_len=2, max_len=120, required=True
        )

    if not partial or 'appliance_category' in payload:
        cat = _clean_text(
            payload.get('appliance_category'), 'appliance_category', min_len=2, max_len=80, required=True
        )
        cleaned['appliance_category'] = cat.upper().replace(' ', '_')

    if not partial or 'preferred_slot' in payload:
        slot = str(payload.get('preferred_slot') or 'MORNING').strip().upper()
        if slot not in PREFERRED_SLOTS:
            raise PrefsValidationError(
                f"preferred_slot must be one of: {', '.join(PREFERRED_SLOTS)}."
            )
        cleaned['preferred_slot'] = slot

    if 'address_id' in payload:
        raw_addr_id = payload.get('address_id')
        if raw_addr_id is None or raw_addr_id == '':
            cleaned['address_id'] = None
        else:
            try:
                addr_id = int(raw_addr_id)
            except (TypeError, ValueError) as exc:
                raise PrefsValidationError("address_id must be a valid integer.") from exc
            if addr_id <= 0:
                raise PrefsValidationError("address_id must be a positive integer.")
            cleaned['address_id'] = addr_id

    if not partial or 'preferred_language' in payload:
        lang = str(payload.get('preferred_language') or 'en').strip().lower()
        if lang not in PREFERRED_LANGUAGES:
            raise PrefsValidationError(
                f"preferred_language must be one of: {', '.join(PREFERRED_LANGUAGES)}."
            )
        cleaned['preferred_language'] = lang

    if 'special_instructions' in payload or not partial:
        cleaned['special_instructions'] = _clean_text(
            payload.get('special_instructions'), 'special_instructions', min_len=1, max_len=500, required=False
        )

    if 'call_before_arrival' in payload:
        cleaned['call_before_arrival'] = parse_bool_field(
            payload.get('call_before_arrival'), 'call_before_arrival'
        )
    elif not partial:
        cleaned['call_before_arrival'] = True

    return cleaned
