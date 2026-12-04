"""
FIXCONNECT - B2B Facility Management Domain Validators
Reuses verified GSTIN & Indian PIN validators from branch_ops without duplicating math.
"""

from datetime import date
from decimal import Decimal, InvalidOperation
import re

from backend.domains.branch_ops.validators import (
    BranchValidationError,
    normalize_state_code,
    validate_gstin as _validate_gstin_shared,
    validate_period_month,
    validate_pincode as _validate_pincode_shared,
)
from backend.domains.b2b_facilities.models import (
    ASSET_HEALTH_STATUSES,
    B2B_ACCOUNT_STATUSES,
    B2B_SLA_TIERS,
    INDUSTRY_SECTORS,
    SITE_CRITICALITY_TIERS,
    WORK_ORDER_PRIORITIES,
    WORK_ORDER_STATUSES,
    WORK_ORDER_TYPES,
)

CODE_REGEX = re.compile(r'^[A-Z0-9][A-Z0-9_-]{2,39}$')
PAN_REGEX = re.compile(r'^[A-Z]{5}[0-9]{4}[A-Z]$')
EMAIL_REGEX = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
PHONE_REGEX = re.compile(r'^[0-9+\-\s]{8,20}$')

WO_TRANSITIONS = {
    'OPEN': {'ASSIGNED', 'CANCELLED'},
    'ASSIGNED': {'IN_PROGRESS', 'CANCELLED'},
    'IN_PROGRESS': {'VERIFIED_DONE', 'CANCELLED'},
    'VERIFIED_DONE': {'INVOICED'},
    'INVOICED': set(),
    'CANCELLED': set(),
}

ACCOUNT_TRANSITIONS = {
    'ONBOARDING': {'ACTIVE', 'TERMINATED'},
    'ACTIVE': {'CREDIT_HOLD', 'TERMINATED'},
    'CREDIT_HOLD': {'ACTIVE', 'TERMINATED'},
    'TERMINATED': set(),
}


class B2BError(Exception):
    status_code = 400

    def __init__(self, message: str, errors=None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.errors = errors
        if status_code is not None:
            self.status_code = status_code


class B2BValidationError(B2BError):
    status_code = 400


class B2BNotFoundError(B2BError):
    status_code = 404


class B2BStateError(B2BError):
    status_code = 409


class B2BConflictError(B2BError):
    status_code = 409


def validate_code(value: str | None, field: str) -> str:
    cleaned = str(value or '').strip().upper()
    if not CODE_REGEX.match(cleaned):
        raise B2BValidationError(f"{field} must be 3-40 uppercase alphanumeric characters ('-', '_' allowed).")
    return cleaned


def validate_gstin_pan(gstin: str | None, pan_number: str | None = None) -> tuple[str, str]:
    try:
        valid_gstin = _validate_gstin_shared(gstin)
    except BranchValidationError as exc:
        raise B2BValidationError(str(exc)) from exc

    extracted_pan = valid_gstin[2:12]
    if pan_number is not None and str(pan_number).strip():
        clean_pan = str(pan_number).strip().upper()
        if not PAN_REGEX.match(clean_pan):
            raise B2BValidationError("pan_number must match Indian PAN format AAAAA9999A.")
        if clean_pan != extracted_pan:
            raise B2BValidationError(
                f"PAN '{clean_pan}' does not match PAN embedded in GSTIN ('{extracted_pan}')."
            )
        return valid_gstin, clean_pan
    return valid_gstin, extracted_pan


def validate_pincode(pincode: str | None) -> str:
    try:
        return _validate_pincode_shared(pincode)
    except BranchValidationError as exc:
        raise B2BValidationError(str(exc)) from exc


def validate_state(state_code: str | None) -> str:
    try:
        return normalize_state_code(state_code)
    except BranchValidationError as exc:
        raise B2BValidationError(str(exc)) from exc


def validate_period(period_month: str | None) -> str:
    try:
        return validate_period_month(period_month)
    except BranchValidationError as exc:
        raise B2BValidationError(str(exc)) from exc


def validate_enum(value: str | None, allowed: tuple[str, ...], field: str, default: str | None = None) -> str:
    if value is None or str(value).strip() == '':
        if default is not None:
            return default
        raise B2BValidationError(f"{field} is required.")
    norm = str(value).strip().upper()
    if norm not in allowed:
        raise B2BValidationError(f"Invalid {field} '{value}'. Allowed: {', '.join(allowed)}.")
    return norm


def parse_money(value, field: str, min_val: Decimal = Decimal('0.00')) -> Decimal:
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise B2BValidationError(f"{field} must be a valid decimal monetary amount.") from exc
    if not dec.is_finite() or dec < min_val:
        raise B2BValidationError(f"{field} must be >= {min_val}.")
    return dec.quantize(Decimal('0.01'))


def parse_iso_date(value, field: str) -> date:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value or '').strip())
    except ValueError as exc:
        raise B2BValidationError(f"{field} must follow YYYY-MM-DD format.") from exc


def validate_email(email: str | None) -> str:
    cleaned = str(email or '').strip().lower()
    if not EMAIL_REGEX.match(cleaned):
        raise B2BValidationError("billing_email must be a valid email address.")
    return cleaned


def validate_phone(phone: str | None) -> str:
    cleaned = str(phone or '').strip()
    if not PHONE_REGEX.match(cleaned):
        raise B2BValidationError("contact_phone must be 8-20 valid phone characters.")
    return cleaned


def validate_work_order_transition(current_status: str, next_status: str) -> str:
    target = validate_enum(next_status, WORK_ORDER_STATUSES, 'status')
    if target not in WO_TRANSITIONS.get(current_status, set()):
        raise B2BStateError(f"Work order transition '{current_status}' -> '{target}' is not allowed.")
    return target


def validate_account_transition(current_status: str, next_status: str) -> str:
    target = validate_enum(next_status, B2B_ACCOUNT_STATUSES, 'status')
    if target not in ACCOUNT_TRANSITIONS.get(current_status, set()):
        raise B2BStateError(f"B2B account transition '{current_status}' -> '{target}' is not allowed.")
    return target


__all__ = [
    'INDUSTRY_SECTORS',
    'B2B_SLA_TIERS',
    'SITE_CRITICALITY_TIERS',
    'ASSET_HEALTH_STATUSES',
    'WORK_ORDER_TYPES',
    'WORK_ORDER_PRIORITIES',
    'B2BError',
    'B2BValidationError',
    'B2BNotFoundError',
    'B2BStateError',
    'B2BConflictError',
    'validate_code',
    'validate_gstin_pan',
    'validate_pincode',
    'validate_state',
    'validate_period',
    'validate_enum',
    'parse_money',
    'parse_iso_date',
    'validate_email',
    'validate_phone',
    'validate_work_order_transition',
    'validate_account_transition',
]
