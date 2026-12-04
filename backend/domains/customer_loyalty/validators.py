"""
FIXCONNECT - Customer Loyalty Domain Validators & Typed Exceptions
"""

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import re

from backend.domains.customer_loyalty.models import (
    COIN_TXN_TYPES,
    LOYALTY_TIERS,
    VOUCHER_STATUSES,
    VOUCHER_TYPES,
)

REFERRAL_CODE_REGEX = re.compile(r'^[A-Z0-9][A-Z0-9_-]{3,23}$')
VOUCHER_CODE_REGEX = re.compile(r'^[A-Z0-9][A-Z0-9_-]{3,35}$')
BOOKING_REF_REGEX = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{1,39}$')


class LoyaltyError(Exception):
    status_code = 400

    def __init__(self, message: str, errors=None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.errors = errors
        if status_code is not None:
            self.status_code = status_code


class LoyaltyValidationError(LoyaltyError):
    status_code = 400


class LoyaltyPermissionError(LoyaltyError):
    status_code = 403


class LoyaltyNotFoundError(LoyaltyError):
    status_code = 404


class LoyaltyConflictError(LoyaltyError):
    status_code = 409


def today_utc() -> date:
    return datetime.now(timezone.utc).date()


def parse_money(value, field_name: str, min_val: Decimal = Decimal('0.01')) -> Decimal:
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise LoyaltyValidationError(f"{field_name} must be a valid decimal number.") from exc
    if not dec.is_finite() or dec < min_val:
        raise LoyaltyValidationError(f"{field_name} must be >= {min_val}.")
    return dec.quantize(Decimal('0.01'))


def parse_int(
    value,
    field_name: str,
    min_val: int | None = None,
    max_val: int | None = None,
    allow_zero: bool = False,
) -> int:
    if isinstance(value, bool) or value is None or str(value).strip() == '':
        raise LoyaltyValidationError(f"{field_name} must be an integer.")
    try:
        parsed = int(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise LoyaltyValidationError(f"{field_name} must be a valid integer.") from exc
    if not allow_zero and parsed == 0:
        raise LoyaltyValidationError(f"{field_name} cannot be zero.")
    if min_val is not None and parsed < min_val:
        raise LoyaltyValidationError(f"{field_name} must be >= {min_val}.")
    if max_val is not None and parsed > max_val:
        raise LoyaltyValidationError(f"{field_name} must be <= {max_val}.")
    return parsed


def validate_birth_month(value) -> int:
    return parse_int(value, 'birth_month', min_val=1, max_val=12, allow_zero=False)


def validate_referral_code(code: str | None) -> str:
    norm = str(code or '').strip().upper()
    if not REFERRAL_CODE_REGEX.match(norm):
        raise LoyaltyValidationError("referral_code must be 4-24 uppercase alphanumeric/hyphen characters.")
    return norm


def validate_voucher_code(code: str | None) -> str:
    norm = str(code or '').strip().upper()
    if not VOUCHER_CODE_REGEX.match(norm):
        raise LoyaltyValidationError("voucher_code format is invalid.")
    return norm


def validate_booking_ref(booking_id: str | None, required: bool = False) -> str | None:
    if booking_id is None or str(booking_id).strip() == '':
        if required:
            raise LoyaltyValidationError("reference_booking_id is required.")
        return None
    norm = str(booking_id).strip()
    if not BOOKING_REF_REGEX.match(norm):
        raise LoyaltyValidationError("reference_booking_id must be 2-40 alphanumeric/hyphen characters.")
    return norm


def validate_enum_optional(value: str | None, allowed: tuple[str, ...], field_name: str) -> str | None:
    if value is None or str(value).strip() == '':
        return None
    norm = str(value).strip().upper()
    if norm not in allowed:
        raise LoyaltyValidationError(f"Invalid {field_name} '{value}'. Allowed: {', '.join(allowed)}.")
    return norm


def validate_txn_type(txn_type: str | None) -> str | None:
    return validate_enum_optional(txn_type, COIN_TXN_TYPES, 'txn_type')


def validate_voucher_status(status: str | None) -> str | None:
    return validate_enum_optional(status, VOUCHER_STATUSES, 'status')


def validate_voucher_type(voucher_type: str | None) -> str:
    norm = validate_enum_optional(voucher_type, VOUCHER_TYPES, 'voucher_type')
    if not norm:
        raise LoyaltyValidationError("voucher_type is required.")
    return norm


def validate_tier(tier: str | None) -> str:
    norm = validate_enum_optional(tier, LOYALTY_TIERS, 'tier')
    if not norm:
        raise LoyaltyValidationError("tier is required.")
    return norm


def parse_iso_date_optional(raw_date, field_name: str = 'as_of_date') -> date | None:
    if raw_date is None or str(raw_date).strip() == '':
        return None
    if isinstance(raw_date, date) and not isinstance(raw_date, datetime):
        return raw_date
    try:
        return date.fromisoformat(str(raw_date).strip())
    except ValueError as exc:
        raise LoyaltyValidationError(f"{field_name} must follow YYYY-MM-DD.") from exc
