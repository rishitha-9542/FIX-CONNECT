"""
FIXCONNECT - AMC Contracts Domain Validators & Typed Exceptions
"""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import json
import re


VALID_TIERS = ('SILVER', 'GOLD', 'PLATINUM', 'INDUSTRIAL')
TIER_RANK = {'SILVER': 1, 'GOLD': 2, 'PLATINUM': 3, 'INDUSTRIAL': 4}
VALID_DURATIONS = (3, 6, 12, 24)
VALID_FREQUENCIES = ('MONTHLY', 'QUARTERLY', 'BIANNUAL')
FREQUENCY_MONTHS = {'MONTHLY': 1, 'QUARTERLY': 3, 'BIANNUAL': 6}
FREQUENCY_DAYS = {'MONTHLY': 30, 'QUARTERLY': 90, 'BIANNUAL': 180}

TIER_ALLOWED_FREQUENCIES = {
    'SILVER': {'QUARTERLY', 'BIANNUAL'},
    'GOLD': {'MONTHLY', 'QUARTERLY', 'BIANNUAL'},
    'PLATINUM': {'MONTHLY', 'QUARTERLY'},
    'INDUSTRIAL': {'MONTHLY', 'QUARTERLY'},
}

TIER_MAX_PARTS_DISCOUNT = {
    'SILVER': Decimal('15.00'),
    'GOLD': Decimal('25.00'),
    'PLATINUM': Decimal('40.00'),
    'INDUSTRIAL': Decimal('50.00'),
}

PINCODE_REGEX = re.compile(r'^[1-9][0-9]{5}$')
PLAN_CODE_REGEX = re.compile(r'^[A-Z0-9][A-Z0-9_-]{2,39}$')
SERIAL_REGEX = re.compile(r'^[A-Z0-9][A-Z0-9\-/]{4,39}$')


class AMCError(Exception):
    """Base domain error for AMC Contracts."""
    status_code = 400

    def __init__(self, message: str, errors=None, status_code: int = None):
        super().__init__(message)
        self.message = message
        self.errors = errors
        if status_code is not None:
            self.status_code = status_code


class AMCValidationError(AMCError):
    status_code = 400


class AMCEntitlementError(AMCError):
    status_code = 403


class AMCNotFoundError(AMCError):
    status_code = 404


class AMCStateError(AMCError):
    status_code = 409


def today_utc() -> date:
    return datetime.now(timezone.utc).date()


def parse_iso_date(value, field_name: str = 'date') -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not value or not isinstance(value, str):
        raise AMCValidationError(f"'{field_name}' must be an ISO YYYY-MM-DD date string.")
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise AMCValidationError(f"Invalid '{field_name}' format '{value}'. Expected YYYY-MM-DD.") from exc


def parse_decimal(value, field_name: str, min_val: Decimal = None, max_val: Decimal = None) -> Decimal:
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise AMCValidationError(f"'{field_name}' must be a valid decimal number.") from exc
    if not dec.is_finite():
        raise AMCValidationError(f"'{field_name}' must be a finite number.")
    if min_val is not None and dec < min_val:
        raise AMCValidationError(f"'{field_name}' must be >= {min_val}.")
    if max_val is not None and dec > max_val:
        raise AMCValidationError(f"'{field_name}' must be <= {max_val}.")
    return dec


def validate_indian_pincode(pincode: str) -> str:
    cleaned = str(pincode or '').strip()
    if not PINCODE_REGEX.match(cleaned):
        raise AMCValidationError(
            "Invalid Indian PIN code. Must be a 6-digit postal code not starting with 0."
        )
    return cleaned


def validate_appliance_serial(serial: str) -> str:
    cleaned = str(serial or '').strip().upper()
    if not SERIAL_REGEX.match(cleaned):
        raise AMCValidationError(
            "Appliance serial number must be 5-40 characters (A-Z, 0-9, '-', '/')."
        )
    alnum_chars = [ch for ch in cleaned if ch.isalnum()]
    if len(alnum_chars) < 4 or len(set(alnum_chars)) <= 1:
        raise AMCValidationError(
            "Appliance serial number appears invalid or placeholder-like."
        )
    return cleaned


def validate_tier_frequency_compatibility(tier: str, visit_frequency: str, duration_months: int) -> None:
    if tier not in VALID_TIERS:
        raise AMCValidationError(f"Unsupported plan tier '{tier}'. Valid tiers: {', '.join(VALID_TIERS)}.")
    if visit_frequency not in VALID_FREQUENCIES:
        raise AMCValidationError(
            f"Unsupported visit frequency '{visit_frequency}'. Valid: {', '.join(VALID_FREQUENCIES)}."
        )
    if duration_months not in VALID_DURATIONS:
        raise AMCValidationError(
            f"Unsupported duration_months '{duration_months}'. Allowed: {', '.join(map(str, VALID_DURATIONS))}."
        )

    allowed_freqs = TIER_ALLOWED_FREQUENCIES[tier]
    if visit_frequency not in allowed_freqs:
        raise AMCValidationError(
            f"Tier '{tier}' is incompatible with '{visit_frequency}' visit frequency. "
            f"Allowed frequencies for {tier}: {', '.join(sorted(allowed_freqs))}."
        )

    if duration_months < FREQUENCY_MONTHS[visit_frequency]:
        raise AMCValidationError(
            f"Contract duration {duration_months} months is too short for '{visit_frequency}' visits."
        )


def validate_plan_payload(payload: dict, partial: bool = False, existing_plan=None) -> dict:
    if not isinstance(payload, dict):
        raise AMCValidationError("Plan payload must be a JSON object.")

    cleaned = {}
    required_fields = (
        'plan_code', 'name', 'tier', 'device_category',
        'duration_months', 'included_visits', 'visit_frequency', 'base_price'
    )
    if not partial:
        missing = [f for f in required_fields if payload.get(f) in (None, '')]
        if missing:
            raise AMCValidationError(f"Missing required plan fields: {', '.join(missing)}.")

    if 'plan_code' in payload:
        code = str(payload['plan_code'] or '').strip().upper()
        if not PLAN_CODE_REGEX.match(code):
            raise AMCValidationError("plan_code must be 3-40 uppercase alphanumeric characters ('-', '_' allowed).")
        cleaned['plan_code'] = code

    if 'name' in payload:
        name = str(payload['name'] or '').strip()
        if len(name) < 3 or len(name) > 120:
            raise AMCValidationError("Plan name must be between 3 and 120 characters.")
        cleaned['name'] = name

    if 'device_category' in payload:
        cat = str(payload['device_category'] or '').strip()
        if len(cat) < 2 or len(cat) > 80:
            raise AMCValidationError("device_category must be between 2 and 80 characters.")
        cleaned['device_category'] = cat

    tier = str(payload.get('tier', existing_plan.tier if existing_plan else '')).strip().upper()
    visit_frequency = str(
        payload.get('visit_frequency', existing_plan.visit_frequency if existing_plan else '')
    ).strip().upper()
    raw_duration = payload.get('duration_months', existing_plan.duration_months if existing_plan else None)
    try:
        duration_months = int(raw_duration)
    except (TypeError, ValueError) as exc:
        raise AMCValidationError("duration_months must be an integer (3, 6, 12, or 24).") from exc

    validate_tier_frequency_compatibility(tier, visit_frequency, duration_months)

    if 'tier' in payload:
        cleaned['tier'] = tier
    if 'visit_frequency' in payload:
        cleaned['visit_frequency'] = visit_frequency
    if 'duration_months' in payload:
        cleaned['duration_months'] = duration_months

    raw_visits = payload.get('included_visits', existing_plan.included_visits if existing_plan else None)
    try:
        included_visits = int(raw_visits)
    except (TypeError, ValueError) as exc:
        raise AMCValidationError("included_visits must be a positive integer.") from exc

    max_cycle_visits = duration_months // FREQUENCY_MONTHS[visit_frequency]
    if included_visits < 1 or included_visits > max_cycle_visits + 2:
        raise AMCValidationError(
            f"included_visits ({included_visits}) is out of bounds for {duration_months}m {visit_frequency} "
            f"(expected 1..{max_cycle_visits + 2})."
        )
    if 'included_visits' in payload:
        cleaned['included_visits'] = included_visits

    if 'base_price' in payload:
        cleaned['base_price'] = parse_decimal(payload['base_price'], 'base_price', min_val=Decimal('100.00'))

    if 'gst_rate_pct' in payload:
        cleaned['gst_rate_pct'] = parse_decimal(
            payload['gst_rate_pct'], 'gst_rate_pct', min_val=Decimal('0.00'), max_val=Decimal('28.00')
        )
    elif not partial:
        cleaned['gst_rate_pct'] = Decimal('18.00')

    if 'parts_discount_pct' in payload:
        parts_disc = parse_decimal(
            payload['parts_discount_pct'],
            'parts_discount_pct',
            min_val=Decimal('0.00'),
            max_val=TIER_MAX_PARTS_DISCOUNT[tier],
        )
        cleaned['parts_discount_pct'] = parts_disc
    elif not partial:
        cleaned['parts_discount_pct'] = Decimal('0.00')

    if 'priority_sla_hours' in payload:
        try:
            sla_hours = int(payload['priority_sla_hours'])
        except (TypeError, ValueError) as exc:
            raise AMCValidationError("priority_sla_hours must be an integer.") from exc
        if sla_hours < 1 or sla_hours > 168:
            raise AMCValidationError("priority_sla_hours must be between 1 and 168 hours.")
        cleaned['priority_sla_hours'] = sla_hours
    elif not partial:
        cleaned['priority_sla_hours'] = 24

    if 'is_active' in payload:
        cleaned['is_active'] = bool(payload['is_active'])
    elif not partial:
        cleaned['is_active'] = True

    if 'features' in payload or 'features_json' in payload:
        raw_features = payload.get('features', payload.get('features_json'))
        if raw_features is None:
            cleaned['features_json'] = '[]'
        elif isinstance(raw_features, list):
            cleaned['features_json'] = json.dumps([str(item).strip() for item in raw_features if str(item).strip()])
        elif isinstance(raw_features, str):
            try:
                parsed = json.loads(raw_features)
                if not isinstance(parsed, list):
                    raise AMCValidationError("features_json must encode a JSON array of feature strings.")
                cleaned['features_json'] = json.dumps(parsed)
            except ValueError as exc:
                raise AMCValidationError("features_json must be valid JSON.") from exc
        else:
            raise AMCValidationError("features must be a list of strings or valid JSON string.")

    return cleaned


def validate_subscription_payload(payload: dict, as_of_date: date = None) -> dict:
    if not isinstance(payload, dict):
        raise AMCValidationError("Subscription payload must be a JSON object.")

    ref_today = as_of_date or today_utc()

    for req in ('plan_id', 'appliance_label', 'appliance_serial', 'service_address', 'pincode'):
        if payload.get(req) in (None, ''):
            raise AMCValidationError(f"Missing required field '{req}'.")

    try:
        plan_id = int(payload['plan_id'])
    except (TypeError, ValueError) as exc:
        raise AMCValidationError("plan_id must be a valid integer.") from exc

    appliance_label = str(payload['appliance_label']).strip()
    if len(appliance_label) < 3 or len(appliance_label) > 120:
        raise AMCValidationError("appliance_label must be between 3 and 120 characters.")

    appliance_serial = validate_appliance_serial(payload['appliance_serial'])

    service_address = str(payload['service_address']).strip()
    if len(service_address) < 10:
        raise AMCValidationError("service_address must be at least 10 characters.")

    pincode = validate_indian_pincode(payload['pincode'])

    raw_units = payload.get('unit_count', 1)
    try:
        unit_count = int(raw_units)
    except (TypeError, ValueError) as exc:
        raise AMCValidationError("unit_count must be an integer.") from exc
    if unit_count < 1 or unit_count > 50:
        raise AMCValidationError("unit_count must be between 1 and 50.")

    if payload.get('start_date'):
        start_date = parse_iso_date(payload['start_date'], 'start_date')
        if start_date < ref_today - timedelta(days=30):
            raise AMCValidationError("start_date cannot be more than 30 days in the past.")
        if start_date > ref_today + timedelta(days=90):
            raise AMCValidationError("start_date cannot be more than 90 days in the future.")
    else:
        start_date = ref_today

    promo_discount_pct = parse_decimal(
        payload.get('promo_discount_pct', '0.00'),
        'promo_discount_pct',
        min_val=Decimal('0.00'),
        max_val=Decimal('30.00'),
    )

    return {
        'plan_id': plan_id,
        'appliance_label': appliance_label,
        'appliance_serial': appliance_serial,
        'service_address': service_address,
        'pincode': pincode,
        'unit_count': unit_count,
        'start_date': start_date,
        'auto_renew': bool(payload.get('auto_renew', True)),
        'promo_discount_pct': promo_discount_pct,
    }


def validate_cancellation_eligibility(subscription) -> None:
    if subscription.status == 'CANCELLED':
        raise AMCStateError("Subscription is already cancelled.")
    if subscription.status == 'EXPIRED':
        raise AMCStateError("Expired subscriptions cannot be cancelled.")
    if subscription.status not in ('PENDING_ACTIVATION', 'ACTIVE', 'PAUSED'):
        raise AMCStateError(f"Subscription in status '{subscription.status}' is not eligible for cancellation.")


def validate_pause_eligibility(subscription) -> None:
    if subscription.status != 'ACTIVE':
        raise AMCStateError(f"Only ACTIVE subscriptions can be paused (current: '{subscription.status}').")


def validate_resume_eligibility(subscription) -> None:
    if subscription.status != 'PAUSED':
        raise AMCStateError(f"Only PAUSED subscriptions can be resumed (current: '{subscription.status}').")


def validate_visit_reschedule(visit, new_date: date, subscription, as_of_date: date = None) -> None:
    ref_today = as_of_date or today_utc()
    if subscription.status != 'ACTIVE':
        raise AMCStateError(f"Cannot reschedule visits on a '{subscription.status}' subscription.")
    if visit.status not in ('UPCOMING', 'BOOKED'):
        raise AMCStateError(f"Visit #{visit.visit_sequence} in status '{visit.status}' cannot be rescheduled.")
    if new_date < ref_today:
        raise AMCValidationError("New scheduled date cannot be in the past.")
    if new_date < subscription.start_date or new_date > subscription.end_date:
        raise AMCValidationError(
            f"New date {new_date.isoformat()} must fall within contract term "
            f"{subscription.start_date.isoformat()}..{subscription.end_date.isoformat()}."
        )
    if new_date < visit.window_start_date or new_date > visit.window_end_date:
        raise AMCValidationError(
            f"New date {new_date.isoformat()} falls outside allowable visit window "
            f"{visit.window_start_date.isoformat()}..{visit.window_end_date.isoformat()}."
        )


def validate_visit_consumption(visit, subscription) -> None:
    if subscription.status != 'ACTIVE':
        raise AMCStateError(f"Cannot consume visits on a '{subscription.status}' subscription.")
    if subscription.visits_remaining <= 0:
        raise AMCStateError("No preventive visits remaining on this subscription.")
    if visit.status != 'UPCOMING':
        raise AMCStateError(f"Only UPCOMING visits can be consumed/booked (current: '{visit.status}').")
