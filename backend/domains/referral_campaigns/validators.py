"""
FIXCONNECT - Referral & Promotional Campaigns Validators and Domain Exceptions
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import re

from backend.domains.referral_campaigns.models import (
    CAMPAIGN_CHANNELS,
    CAMPAIGN_STATUSES,
    DISCOUNT_TYPES,
)

CODE_RE = re.compile(r'^[A-Z0-9_-]{3,48}$')

CAMPAIGN_TRANSITIONS = {
    'DRAFT': {'ACTIVE', 'PAUSED', 'EXPIRED'},
    'ACTIVE': {'PAUSED', 'EXHAUSTED', 'EXPIRED'},
    'PAUSED': {'ACTIVE', 'EXPIRED'},
    'EXHAUSTED': {'ACTIVE', 'EXPIRED'},
    'EXPIRED': set(),
}


class CampaignError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class CampaignValidationError(CampaignError):
    status_code = 400


class CampaignForbiddenError(CampaignError):
    status_code = 403


class CampaignNotFoundError(CampaignError):
    status_code = 404


class CampaignStateError(CampaignError):
    status_code = 409


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_decimal(
    value,
    field: str,
    min_val: Decimal = Decimal('0.00'),
    max_val: Decimal | None = None,
) -> Decimal:
    """Parses and quantizes a finite Decimal value with inclusive bounds."""
    if value is None or isinstance(value, bool):
        raise CampaignValidationError(f"{field} is required.")
    try:
        dec = Decimal(str(value).strip())
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise CampaignValidationError(f"{field} must be a valid decimal.") from exc

    if not dec.is_finite():
        raise CampaignValidationError(f"{field} must be finite.")
    if dec < min_val:
        raise CampaignValidationError(f"{field} must be >= {min_val}.")
    if max_val is not None and dec > max_val:
        raise CampaignValidationError(f"{field} must be <= {max_val}.")
    return dec.quantize(Decimal('0.01'))


def parse_int(
    value,
    field: str,
    min_val: int = 0,
    max_val: int | None = None,
) -> int:
    """Parses an integer value with inclusive bounds."""
    if value is None or isinstance(value, bool):
        raise CampaignValidationError(f"{field} is required.")
    try:
        num = int(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise CampaignValidationError(f"{field} must be an integer.") from exc

    if num < min_val:
        raise CampaignValidationError(f"{field} must be >= {min_val}.")
    if max_val is not None and num > max_val:
        raise CampaignValidationError(f"{field} must be <= {max_val}.")
    return num


def validate_code(value: str | None, field: str = 'campaign_code') -> str:
    """Normalizes and validates uppercase alphanumeric/underscore/hyphen campaign or coupon codes."""
    cleaned = str(value or '').strip().upper()
    if not CODE_RE.match(cleaned):
        raise CampaignValidationError(
            f"{field} must be 3-48 uppercase alphanumeric, underscore, or hyphen characters."
        )
    return cleaned


def validate_enum(
    value: str | None,
    allowed: tuple[str, ...],
    field: str,
    default: str | None = None,
) -> str:
    """Normalizes and validates enum strings."""
    if value is None or str(value).strip() == '':
        if default is not None:
            return default
        raise CampaignValidationError(f"{field} is required.")
    norm = str(value).strip().upper()
    if norm not in allowed:
        raise CampaignValidationError(f"Invalid {field} '{value}'. Allowed: {', '.join(allowed)}.")
    return norm


def validate_datetime(value, field: str, default: datetime | None = None) -> datetime:
    """Parses ISO-8601 datetime strings or datetime objects into naive UTC."""
    if value is None or (isinstance(value, str) and not value.strip()):
        if default is not None:
            return default
        raise CampaignValidationError(f"{field} is required.")
    if isinstance(value, datetime):
        dt = value
    else:
        raw = str(value).strip()
        if raw.endswith('Z'):
            raw = raw[:-1] + '+00:00'
        try:
            dt = datetime.fromisoformat(raw)
        except ValueError as exc:
            raise CampaignValidationError(f"{field} must be a valid ISO-8601 datetime.") from exc

    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def validate_string_list(value, field: str) -> list[str]:
    """Parses a list of strings or comma-separated string into unique trimmed entries."""
    if value is None:
        return []
    if isinstance(value, str):
        items = [part.strip() for part in value.split(',')]
    elif isinstance(value, list):
        items = [str(part).strip() for part in value]
    else:
        raise CampaignValidationError(f"{field} must be a list of strings or comma-separated text.")

    seen = set()
    cleaned: list[str] = []
    for item in items:
        if not item:
            continue
        key = item.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(item)
    return cleaned


def validate_campaign_payload(payload: dict) -> dict:
    """Validates and normalizes a promotional campaign creation payload."""
    if not isinstance(payload, dict):
        raise CampaignValidationError("JSON object required.")

    campaign_code = validate_code(payload.get('campaign_code'), 'campaign_code')
    name = str(payload.get('name') or '').strip()
    if len(name) < 3 or len(name) > 140:
        raise CampaignValidationError("name must be between 3 and 140 characters.")

    channel = validate_enum(payload.get('channel'), CAMPAIGN_CHANNELS, 'channel')
    discount_type = validate_enum(payload.get('discount_type'), DISCOUNT_TYPES, 'discount_type')

    if discount_type == 'PERCENTAGE':
        discount_value = parse_decimal(
            payload.get('discount_value'),
            'discount_value',
            min_val=Decimal('0.01'),
            max_val=Decimal('100.00'),
        )
        raw_max_disc = payload.get('max_discount_inr')
        max_discount_inr = (
            parse_decimal(raw_max_disc, 'max_discount_inr', min_val=Decimal('0.01'))
            if raw_max_disc is not None and str(raw_max_disc).strip() != ''
            else None
        )
    else:
        discount_value = parse_decimal(
            payload.get('discount_value'),
            'discount_value',
            min_val=Decimal('0.01'),
        )
        raw_max_disc = payload.get('max_discount_inr')
        max_discount_inr = (
            parse_decimal(raw_max_disc, 'max_discount_inr', min_val=Decimal('0.01'))
            if raw_max_disc is not None and str(raw_max_disc).strip() != ''
            else discount_value
        )

    min_order_inr = parse_decimal(payload.get('min_order_inr', '0.00'), 'min_order_inr', min_val=Decimal('0.00'))
    total_budget_inr = parse_decimal(payload.get('total_budget_inr'), 'total_budget_inr', min_val=Decimal('0.01'))
    max_global_uses = parse_int(payload.get('max_global_uses', 500), 'max_global_uses', min_val=1)
    max_uses_per_customer = parse_int(payload.get('max_uses_per_customer', 1), 'max_uses_per_customer', min_val=1)

    now = _utcnow()
    valid_from = validate_datetime(payload.get('valid_from'), 'valid_from', default=now)
    valid_to = validate_datetime(payload.get('valid_to'), 'valid_to', default=now + timedelta(days=30))
    if valid_to <= valid_from:
        raise CampaignValidationError("valid_to must be strictly after valid_from.")

    status = validate_enum(payload.get('status'), ('DRAFT', 'ACTIVE', 'PAUSED'), 'status', default='ACTIVE')
    allowed_cities = validate_string_list(payload.get('allowed_cities'), 'allowed_cities')
    allowed_categories = validate_string_list(payload.get('allowed_categories'), 'allowed_categories')

    raw_coupons = payload.get('coupon_codes')
    if raw_coupons is None and payload.get('coupon_code'):
        raw_coupons = [payload.get('coupon_code')]
    if raw_coupons is None:
        coupon_codes = [campaign_code]
    else:
        raw_list = validate_string_list(raw_coupons, 'coupon_codes')
        if not raw_list:
            raise CampaignValidationError("At least one valid coupon code is required.")
        coupon_codes = [validate_code(code, 'coupon_code') for code in raw_list]

    return {
        'campaign_code': campaign_code,
        'name': name,
        'channel': channel,
        'discount_type': discount_type,
        'discount_value': discount_value,
        'max_discount_inr': max_discount_inr,
        'min_order_inr': min_order_inr,
        'allowed_cities': allowed_cities,
        'allowed_categories': allowed_categories,
        'total_budget_inr': total_budget_inr,
        'max_global_uses': max_global_uses,
        'max_uses_per_customer': max_uses_per_customer,
        'valid_from': valid_from,
        'valid_to': valid_to,
        'status': status,
        'coupon_codes': coupon_codes,
    }


def validate_status_transition(current_status: str, next_status: str | None) -> str:
    """Validates campaign lifecycle state transitions."""
    target = validate_enum(next_status, CAMPAIGN_STATUSES, 'status')
    allowed_next = CAMPAIGN_TRANSITIONS.get(current_status, set())
    if target not in allowed_next:
        raise CampaignStateError(
            f"Campaign status transition '{current_status}' -> '{target}' is not allowed."
        )
    return target


__all__ = [
    'CAMPAIGN_CHANNELS',
    'CAMPAIGN_STATUSES',
    'DISCOUNT_TYPES',
    'CAMPAIGN_TRANSITIONS',
    'CampaignError',
    'CampaignValidationError',
    'CampaignForbiddenError',
    'CampaignNotFoundError',
    'CampaignStateError',
    'parse_decimal',
    'parse_int',
    'validate_code',
    'validate_enum',
    'validate_datetime',
    'validate_string_list',
    'validate_campaign_payload',
    'validate_status_transition',
]
