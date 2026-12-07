"""
FIXCONNECT - Asset Lifecycle Validators & Domain Exceptions
"""

from datetime import date, datetime
import re


ALLOWED_CATEGORIES = {
    'WASHING_MACHINE',
    'REFRIGERATOR',
    'AIR_CONDITIONER',
    'TELEVISION',
    'MICROWAVE',
    'WATER_PURIFIER',
    'GEYSER',
    'LAPTOP_PC',
}

ALLOWED_ASSET_STATUSES = {'ACTIVE', 'MAINTENANCE_DUE', 'DECOMMISSIONED', 'REPLACED'}
ALLOWED_PM_PRIORITIES = {'ROUTINE', 'ELEVATED', 'CRITICAL'}
ALLOWED_PM_STATUSES = {'SCHEDULED', 'DUE_SOON', 'OVERDUE', 'COMPLETED', 'CANCELLED'}
ERROR_CODE_RE = re.compile(r'^[A-Z0-9_-]{2,20}$')


class AssetLifecycleError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class AssetValidationError(AssetLifecycleError):
    status_code = 422


class AssetNotFoundError(AssetLifecycleError):
    status_code = 404


class AssetAccessDeniedError(AssetLifecycleError):
    status_code = 403


def normalize_category(raw_category: str) -> str:
    clean = str(raw_category or '').strip().upper().replace(' ', '_').replace('-', '_')
    aliases = {
        'WM': 'WASHING_MACHINE',
        'FRIDGE': 'REFRIGERATOR',
        'AC': 'AIR_CONDITIONER',
        'TV': 'TELEVISION',
        'RO': 'WATER_PURIFIER',
    }
    clean = aliases.get(clean, clean)
    if clean not in ALLOWED_CATEGORIES:
        raise AssetValidationError(
            f"Unsupported appliance category '{raw_category}'. Allowed: {', '.join(sorted(ALLOWED_CATEGORIES))}"
        )
    return clean


def parse_iso_date(raw_date: str, field_name: str = 'purchase_date') -> date:
    text = str(raw_date or '').strip()
    if not text:
        raise AssetValidationError(f"{field_name} is required in YYYY-MM-DD format")
    try:
        return datetime.strptime(text, '%Y-%m-%d').date()
    except ValueError as exc:
        raise AssetValidationError(f"{field_name} must use YYYY-MM-DD format") from exc


def validate_positive_amount(val, field_name: str, minimum: float = 1.0, maximum: float = 500000.0) -> float:
    try:
        num = float(val)
    except (TypeError, ValueError) as exc:
        raise AssetValidationError(f"{field_name} must be numeric") from exc
    if num < minimum or num > maximum:
        raise AssetValidationError(f"{field_name} must be between {minimum} and {maximum}")
    return round(num, 2)


def validate_asset_payload(data: dict) -> dict:
    if not isinstance(data, dict):
        raise AssetValidationError("Request JSON payload is required")
    category = normalize_category(data.get('category'))
    brand = str(data.get('brand') or '').strip()
    model_number = str(data.get('model_number') or '').strip()
    if len(brand) < 2 or len(model_number) < 2:
        raise AssetValidationError("brand and model_number must each be at least 2 characters")

    purchase_dt = parse_iso_date(data.get('purchase_date'), 'purchase_date')
    if purchase_dt > date.today():
        raise AssetValidationError("purchase_date cannot be in the future")

    price = validate_positive_amount(data.get('purchase_price_inr'), 'purchase_price_inr', minimum=500.0, maximum=400000.0)

    lifespan_raw = data.get('expected_lifespan_years', 10)
    try:
        lifespan = int(lifespan_raw)
    except (TypeError, ValueError) as exc:
        raise AssetValidationError("expected_lifespan_years must be an integer") from exc
    if lifespan < 3 or lifespan > 25:
        raise AssetValidationError("expected_lifespan_years must be between 3 and 25")

    kwh = validate_positive_amount(data.get('annual_kwh_baseline', 420.0), 'annual_kwh_baseline', minimum=10.0, maximum=10000.0)
    return {
        'category': category,
        'brand': brand[:80],
        'model_number': model_number[:100],
        'serial_number': str(data.get('serial_number') or '').strip()[:100] or None,
        'purchase_date': purchase_dt.isoformat(),
        'purchase_price_inr': price,
        'expected_lifespan_years': lifespan,
        'annual_kwh_baseline': kwh,
        'notes': str(data.get('notes') or '').strip() or None,
    }


def validate_telemetry_payload(data: dict) -> dict:
    if not isinstance(data, dict):
        raise AssetValidationError("Request JSON payload is required")
    raw_code = str(data.get('error_code') or '').strip().upper()
    if not ERROR_CODE_RE.match(raw_code):
        raise AssetValidationError("error_code must contain 2-20 alphanumeric, hyphen, or underscore characters")

    voltage = None
    if data.get('voltage_reading_v') is not None:
        voltage = validate_positive_amount(data['voltage_reading_v'], 'voltage_reading_v', minimum=80.0, maximum=440.0)

    ambient = None
    if data.get('ambient_temp_c') is not None:
        try:
            ambient = round(float(data['ambient_temp_c']), 1)
        except (TypeError, ValueError) as exc:
            raise AssetValidationError("ambient_temp_c must be numeric") from exc
        if ambient < -30.0 or ambient > 75.0:
            raise AssetValidationError("ambient_temp_c must be between -30 and 75")

    return {
        'error_code': raw_code,
        'voltage_reading_v': voltage,
        'ambient_temp_c': ambient,
    }


def validate_pm_payload(data: dict) -> dict:
    if not isinstance(data, dict):
        raise AssetValidationError("Request JSON payload is required")
    title = str(data.get('task_title') or '').strip()
    if len(title) < 4:
        raise AssetValidationError("task_title must be at least 4 characters")

    due_dt = parse_iso_date(data.get('next_due_date'), 'next_due_date')
    interval = int(data.get('interval_days', 180))
    if interval < 14 or interval > 730:
        raise AssetValidationError("interval_days must be between 14 and 730")

    priority = str(data.get('priority') or 'ROUTINE').strip().upper()
    if priority not in ALLOWED_PM_PRIORITIES:
        raise AssetValidationError("priority must be ROUTINE, ELEVATED, or CRITICAL")

    est_cost = validate_positive_amount(data.get('estimated_cost_inr', 499.0), 'estimated_cost_inr', minimum=0.0, maximum=50000.0)
    return {
        'task_title': title[:140],
        'next_due_date': due_dt.isoformat(),
        'interval_days': interval,
        'priority': priority,
        'estimated_cost_inr': est_cost,
    }
