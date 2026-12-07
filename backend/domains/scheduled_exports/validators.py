"""
FIXCONNECT - Scheduled Exports Validators & Domain Exceptions
"""

from datetime import date
from decimal import Decimal, InvalidOperation
import json
import re

from backend.domains.scheduled_exports.models import (
    ARTIFACT_STATUSES,
    CADENCES,
    DATASET_KEYS,
    OUTPUT_FORMATS,
)

CODE_RE = re.compile(r'^[A-Z0-9][A-Z0-9_-]{2,63}$')
EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')

ALLOWED_FILTER_KEYS = {
    'start_date',
    'end_date',
    'status',
    'area',
    'city',
    'base_area',
    'device_category',
    'category',
    'payment_status',
    'payment_method',
    'payment_type',
    'availability',
    'min_amount',
    'min_reliability',
    'oem_only',
    'low_stock_only',
    'covered_only',
    'limit',
}


class ScheduledExportError(Exception):
    """Base domain exception for scheduled exports."""

    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class ExportValidationError(ScheduledExportError):
    status_code = 400


class ExportNotFoundError(ScheduledExportError):
    status_code = 404


class ExportConflictError(ScheduledExportError):
    status_code = 409


class ExportTokenError(ScheduledExportError):
    status_code = 403


class ExportExpiredError(ScheduledExportError):
    status_code = 410


def validate_enum(val: str | None, allowed: tuple[str, ...], field: str, default: str | None = None) -> str:
    if val is None or str(val).strip() == '':
        if default is not None:
            return default
        raise ExportValidationError(f"{field} is required.")
    norm = str(val).strip().upper()
    if norm not in allowed:
        raise ExportValidationError(f"Invalid {field} '{val}'. Allowed: {', '.join(allowed)}.")
    return norm


def validate_code(val: str | None, field: str) -> str:
    norm = str(val or '').strip().upper()
    if not CODE_RE.match(norm):
        raise ExportValidationError(
            f"{field} must be 3-64 characters using A-Z, 0-9, '_' or '-' and start with alphanumeric."
        )
    return norm


def validate_name(val: str | None, field: str = 'name', min_len: int = 2, max_len: int = 140) -> str:
    text = str(val or '').strip()
    if len(text) < min_len or len(text) > max_len:
        raise ExportValidationError(f"{field} must be between {min_len} and {max_len} characters.")
    return text


def parse_optional_iso_date(val, field: str) -> date | None:
    if val is None or str(val).strip() == '':
        return None
    if isinstance(val, date):
        return val
    try:
        return date.fromisoformat(str(val).strip())
    except ValueError as exc:
        raise ExportValidationError(f"{field} must be in YYYY-MM-DD format.") from exc


def validate_filter_params(dataset_key: str, raw_params) -> dict:
    """Normalizes and validates saved or ad-hoc dataset filter parameters."""
    validate_enum(dataset_key, DATASET_KEYS, 'dataset_key')
    if raw_params is None or raw_params == '':
        return {}
    if isinstance(raw_params, str):
        try:
            raw_params = json.loads(raw_params)
        except ValueError as exc:
            raise ExportValidationError("filter_params must be a valid JSON object.") from exc
    if not isinstance(raw_params, dict):
        raise ExportValidationError("filter_params must be a JSON object.")

    unknown = sorted(set(raw_params.keys()) - ALLOWED_FILTER_KEYS)
    if unknown:
        raise ExportValidationError(f"Unsupported filter parameter(s): {', '.join(unknown)}.")

    cleaned: dict = {}

    start_dt = parse_optional_iso_date(raw_params.get('start_date'), 'start_date')
    end_dt = parse_optional_iso_date(raw_params.get('end_date'), 'end_date')
    if start_dt and end_dt and start_dt > end_dt:
        raise ExportValidationError("start_date cannot be after end_date.")
    if start_dt:
        cleaned['start_date'] = start_dt.isoformat()
    if end_dt:
        cleaned['end_date'] = end_dt.isoformat()

    for str_key in (
        'status',
        'area',
        'city',
        'base_area',
        'device_category',
        'category',
        'payment_status',
        'payment_method',
        'payment_type',
        'availability',
    ):
        if str_key in raw_params and raw_params[str_key] is not None:
            val = str(raw_params[str_key]).strip()
            if val:
                cleaned[str_key] = val[:100]

    if 'min_amount' in raw_params and raw_params['min_amount'] not in (None, ''):
        try:
            amt = Decimal(str(raw_params['min_amount']))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ExportValidationError("min_amount must be a valid decimal.") from exc
        if not amt.is_finite() or amt < Decimal('0.00'):
            raise ExportValidationError("min_amount must be >= 0.")
        cleaned['min_amount'] = f"{amt.quantize(Decimal('0.01'))}"

    if 'min_reliability' in raw_params and raw_params['min_reliability'] not in (None, ''):
        try:
            rel = int(raw_params['min_reliability'])
        except (TypeError, ValueError) as exc:
            raise ExportValidationError("min_reliability must be an integer between 0 and 100.") from exc
        if rel < 0 or rel > 100:
            raise ExportValidationError("min_reliability must be between 0 and 100.")
        cleaned['min_reliability'] = rel

    for bool_key in ('oem_only', 'low_stock_only', 'covered_only'):
        if bool_key in raw_params and raw_params[bool_key] is not None:
            raw_b = raw_params[bool_key]
            if isinstance(raw_b, bool):
                cleaned[bool_key] = raw_b
            elif isinstance(raw_b, str) and raw_b.strip().lower() in ('true', 'false', '1', '0'):
                cleaned[bool_key] = raw_b.strip().lower() in ('true', '1')
            else:
                raise ExportValidationError(f"{bool_key} must be a boolean.")

    if 'limit' in raw_params and raw_params['limit'] not in (None, ''):
        try:
            lim = int(raw_params['limit'])
        except (TypeError, ValueError) as exc:
            raise ExportValidationError("limit must be an integer between 1 and 5000.") from exc
        if lim < 1 or lim > 5000:
            raise ExportValidationError("limit must be between 1 and 5000.")
        cleaned['limit'] = lim

    return cleaned


def validate_recipients(raw_recipients) -> list[str]:
    """Validates non-empty briefing recipient email list."""
    if isinstance(raw_recipients, str):
        candidates = [part.strip() for part in raw_recipients.split(',') if part.strip()]
    elif isinstance(raw_recipients, list):
        candidates = [str(item or '').strip() for item in raw_recipients if str(item or '').strip()]
    else:
        raise ExportValidationError("recipients must be a list of email addresses or comma-separated string.")

    if not candidates:
        raise ExportValidationError("At least one valid recipient email is required.")
    if len(candidates) > 20:
        raise ExportValidationError("Cannot configure more than 20 recipients per schedule.")

    seen = set()
    normalized: list[str] = []
    for email in candidates:
        low = email.lower()
        if not EMAIL_RE.match(low):
            raise ExportValidationError(f"Invalid recipient email '{email}'.")
        if low not in seen:
            seen.add(low)
            normalized.append(low)
    return normalized


def validate_ttl_minutes(raw_ttl, default: int = 60) -> int:
    if raw_ttl is None or raw_ttl == '':
        return default
    try:
        ttl = int(raw_ttl)
    except (TypeError, ValueError) as exc:
        raise ExportValidationError("ttl_minutes must be an integer between 1 and 10080.") from exc
    if ttl < 1 or ttl > 10080:
        raise ExportValidationError("ttl_minutes must be between 1 and 10080 (7 days).")
    return ttl


__all__ = [
    'ARTIFACT_STATUSES',
    'CADENCES',
    'DATASET_KEYS',
    'OUTPUT_FORMATS',
    'ScheduledExportError',
    'ExportValidationError',
    'ExportNotFoundError',
    'ExportConflictError',
    'ExportTokenError',
    'ExportExpiredError',
    'validate_enum',
    'validate_code',
    'validate_name',
    'parse_optional_iso_date',
    'validate_filter_params',
    'validate_recipients',
    'validate_ttl_minutes',
]
