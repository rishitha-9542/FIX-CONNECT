"""
FIXCONNECT - Appliance Passport Validators
Reuses shared AMC serial & Indian PIN validation where appropriate.
"""

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation

from backend.domains.amc_contracts.validators import (
    AMCValidationError,
    validate_appliance_serial,
    validate_indian_pincode,
)
from backend.domains.appliance_passport.models import SERVICE_EVENT_TYPES


class PassportError(Exception):
    status_code = 400

    def __init__(self, message: str, errors=None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.errors = errors
        if status_code is not None:
            self.status_code = status_code


class PassportValidationError(PassportError):
    status_code = 400


class PassportPermissionError(PassportError):
    status_code = 403


class PassportNotFoundError(PassportError):
    status_code = 404


class PassportStateError(PassportError):
    status_code = 409


def validate_serial(serial: str | None) -> str:
    try:
        return validate_appliance_serial(serial or '')
    except AMCValidationError as exc:
        raise PassportValidationError(str(exc)) from exc


def validate_optional_pincode(pincode: str | None) -> str | None:
    if pincode is None or str(pincode).strip() == '':
        return None
    try:
        return validate_indian_pincode(pincode)
    except AMCValidationError as exc:
        raise PassportValidationError(str(exc)) from exc


def validate_decimal_money(value, field_name: str, min_val: Decimal = Decimal('0.00')) -> Decimal:
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise PassportValidationError(f"{field_name} must be a valid decimal number.") from exc
    if not dec.is_finite() or dec < min_val:
        raise PassportValidationError(f"{field_name} must be >= {min_val}.")
    return dec.quantize(Decimal('0.01'))


def parse_purchase_date(raw_date) -> date:
    if isinstance(raw_date, date) and not isinstance(raw_date, datetime):
        parsed = raw_date
    else:
        try:
            parsed = date.fromisoformat(str(raw_date or '').strip())
        except ValueError as exc:
            raise PassportValidationError("purchase_date must follow YYYY-MM-DD.") from exc
    today = datetime.now(timezone.utc).date()
    if parsed > today:
        raise PassportValidationError("purchase_date cannot be in the future.")
    return parsed


def validate_event_type(event_type: str | None) -> str:
    norm = str(event_type or '').strip().upper()
    if norm not in SERVICE_EVENT_TYPES:
        raise PassportValidationError(f"Invalid event_type '{event_type}'. Allowed: {', '.join(SERVICE_EVENT_TYPES)}.")
    return norm
