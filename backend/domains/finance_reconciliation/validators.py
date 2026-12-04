"""
FIXCONNECT - Finance Reconciliation Validators & Exceptions
"""

from datetime import date
from decimal import Decimal, InvalidOperation
from backend.domains.branch_ops.validators import BranchValidationError, validate_gstin
from backend.domains.finance_reconciliation.models import (
    BATCH_STATUSES,
    CHARGEBACK_STATUSES,
    GATEWAYS,
    NOTE_REASONS,
    NOTE_TYPES,
    REFUND_RAILS,
)

BATCH_TRANSITIONS = {
    'PREPARED': {'APPROVED'},
    'APPROVED': {'DISBURSED'},
    'DISBURSED': {'RECONCILED'},
    'RECONCILED': set(),
}

CB_TRANSITIONS = {
    'OPEN': {'EVIDENCE_SUBMITTED', 'LOST'},
    'EVIDENCE_SUBMITTED': {'WON', 'LOST'},
    'WON': set(),
    'LOST': set(),
}


class FinanceReconError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class FinanceValidationError(FinanceReconError):
    status_code = 400


class FinanceNotFoundError(FinanceReconError):
    status_code = 404


class FinanceStateError(FinanceReconError):
    status_code = 409


def parse_money(val, field: str, min_val: Decimal = Decimal('0.00')) -> Decimal:
    try:
        dec = Decimal(str(val))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise FinanceValidationError(f"{field} must be a valid decimal.") from exc
    if not dec.is_finite() or dec < min_val:
        raise FinanceValidationError(f"{field} must be >= {min_val}.")
    return dec.quantize(Decimal('0.01'))


def validate_optional_gstin(gstin: str | None) -> str | None:
    if gstin is None or str(gstin).strip() == '':
        return None
    try:
        return validate_gstin(gstin)
    except BranchValidationError as exc:
        raise FinanceValidationError(str(exc)) from exc


def validate_enum(val: str | None, allowed: tuple[str, ...], field: str, default: str | None = None) -> str:
    if val is None or str(val).strip() == '':
        if default is not None:
            return default
        raise FinanceValidationError(f"{field} is required.")
    norm = str(val).strip().upper()
    if norm not in allowed:
        raise FinanceValidationError(f"Invalid {field} '{val}'. Allowed: {', '.join(allowed)}.")
    return norm


def parse_iso_date(val, field: str) -> date:
    if isinstance(val, date):
        return val
    try:
        return date.fromisoformat(str(val or '').strip())
    except ValueError as exc:
        raise FinanceValidationError(f"{field} must be YYYY-MM-DD.") from exc


def validate_batch_transition(cur: str, nxt: str) -> str:
    t = validate_enum(nxt, BATCH_STATUSES, 'status')
    if t not in BATCH_TRANSITIONS.get(cur, set()):
        raise FinanceStateError(f"Refund batch transition '{cur}' -> '{t}' is not allowed.")
    return t


def validate_cb_transition(cur: str, nxt: str) -> str:
    t = validate_enum(nxt, CHARGEBACK_STATUSES, 'status')
    if t not in CB_TRANSITIONS.get(cur, set()):
        raise FinanceStateError(f"Chargeback transition '{cur}' -> '{t}' is not allowed.")
    return t


__all__ = [
    'NOTE_TYPES', 'NOTE_REASONS', 'REFUND_RAILS', 'GATEWAYS',
    'FinanceReconError', 'FinanceValidationError', 'FinanceNotFoundError', 'FinanceStateError',
    'parse_money', 'validate_optional_gstin', 'validate_enum', 'parse_iso_date',
    'validate_batch_transition', 'validate_cb_transition',
]
