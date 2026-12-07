"""
FIXCONNECT - Incentives & Payroll Validators and Domain Exceptions
"""

import re
from decimal import Decimal, InvalidOperation

from backend.domains.incentives_payroll.models import ADJUSTMENT_TYPES, SLIP_STATUSES

PAY_MONTH_RE = re.compile(r'^\d{4}-(0[1-9]|1[0-2])$')
TIER_CODE_RE = re.compile(r'^[A-Z0-9_]{2,32}$')
UTR_RE = re.compile(r'^[A-Za-z0-9\-_]{6,64}$')

ENTITY_TYPES = ('INDIVIDUAL', 'HUF', 'FIRM', 'COMPANY')

SLIP_TRANSITIONS = {
    'DRAFT': {'APPROVED', 'VOIDED'},
    'APPROVED': {'PAID', 'VOIDED'},
    'PAID': set(),
    'VOIDED': set(),
}


class PayrollError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class PayrollValidationError(PayrollError):
    status_code = 400


class PayrollForbiddenError(PayrollError):
    status_code = 403


class PayrollNotFoundError(PayrollError):
    status_code = 404


class PayrollStateError(PayrollError):
    status_code = 409


def parse_decimal(
    value,
    field: str,
    min_val: Decimal = Decimal('0.00'),
    max_val: Decimal | None = None,
) -> Decimal:
    """Parses and quantizes a finite Decimal value with optional inclusive bounds."""
    if value is None or isinstance(value, bool):
        raise PayrollValidationError(f"{field} is required.")
    try:
        dec = Decimal(str(value).strip())
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise PayrollValidationError(f"{field} must be a valid decimal.") from exc

    if not dec.is_finite():
        raise PayrollValidationError(f"{field} must be finite.")
    if dec < min_val:
        raise PayrollValidationError(f"{field} must be >= {min_val}.")
    if max_val is not None and dec > max_val:
        raise PayrollValidationError(f"{field} must be <= {max_val}.")
    return dec.quantize(Decimal('0.01'))


def parse_int(
    value,
    field: str,
    min_val: int = 0,
    max_val: int | None = None,
) -> int:
    """Parses an integer value with inclusive bounds."""
    if value is None or isinstance(value, bool):
        raise PayrollValidationError(f"{field} is required.")
    try:
        num = int(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise PayrollValidationError(f"{field} must be an integer.") from exc

    if num < min_val:
        raise PayrollValidationError(f"{field} must be >= {min_val}.")
    if max_val is not None and num > max_val:
        raise PayrollValidationError(f"{field} must be <= {max_val}.")
    return num


def validate_pay_month(value: str | None) -> str:
    """Validates YYYY-MM pay month strings."""
    cleaned = str(value or '').strip()
    if not PAY_MONTH_RE.match(cleaned):
        raise PayrollValidationError("pay_month must be in YYYY-MM format.")
    return cleaned


def validate_tier_code(value: str | None) -> str:
    """Validates uppercase tier code identifiers."""
    cleaned = str(value or '').strip().upper()
    if not TIER_CODE_RE.match(cleaned):
        raise PayrollValidationError("tier_code must be 2-32 uppercase alphanumeric/underscore characters.")
    return cleaned


def validate_enum(value: str | None, allowed: tuple[str, ...], field: str, default: str | None = None) -> str:
    """Normalizes and validates enum strings."""
    if value is None or str(value).strip() == '':
        if default is not None:
            return default
        raise PayrollValidationError(f"{field} is required.")
    norm = str(value).strip().upper()
    if norm not in allowed:
        raise PayrollValidationError(f"Invalid {field} '{value}'. Allowed: {', '.join(allowed)}.")
    return norm


def validate_utr(value: str | None) -> str:
    """Validates bank UTR / NEFT / IMPS reference when settling a slip."""
    cleaned = str(value or '').strip()
    if not UTR_RE.match(cleaned):
        raise PayrollValidationError("Valid utr_reference (6-64 alphanumeric characters) is required when marking PAID.")
    return cleaned


def validate_slip_transition(current_status: str, next_status: str) -> str:
    """Validates payout slip state machine transitions."""
    target = validate_enum(next_status, SLIP_STATUSES, 'status')
    allowed_next = SLIP_TRANSITIONS.get(current_status, set())
    if target not in allowed_next:
        raise PayrollStateError(f"Payout slip transition '{current_status}' -> '{target}' is not allowed.")
    return target


__all__ = [
    'ADJUSTMENT_TYPES',
    'SLIP_STATUSES',
    'ENTITY_TYPES',
    'SLIP_TRANSITIONS',
    'PayrollError',
    'PayrollValidationError',
    'PayrollForbiddenError',
    'PayrollNotFoundError',
    'PayrollStateError',
    'parse_decimal',
    'parse_int',
    'validate_pay_month',
    'validate_tier_code',
    'validate_enum',
    'validate_utr',
    'validate_slip_transition',
]
