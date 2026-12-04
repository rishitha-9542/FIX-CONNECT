"""
FIXCONNECT - Demand Forecasting & Replenishment Validators
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Dict

from backend.domains.demand_forecasting.models import SEASONAL_CATEGORIES

VALID_SERVICE_LEVELS = (0.90, 0.95, 0.98, 0.99, 0.999)
REVIEWABLE_STATUSES = ('APPROVED_FOR_PO', 'DISMISSED')


class DemandForecastError(Exception):
    """Typed domain validation error for demand forecasting & auto-replenishment."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _to_decimal(value: Any, field_name: str, *, allow_zero: bool = False) -> Decimal:
    try:
        dec = Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise DemandForecastError(f"Invalid decimal for '{field_name}'") from exc
    if allow_zero:
        if dec < Decimal('0.00'):
            raise DemandForecastError(f"'{field_name}' cannot be negative")
    elif dec <= Decimal('0.00'):
        raise DemandForecastError(f"'{field_name}' must be > 0")
    return dec


def _to_float(value: Any, field_name: str, *, allow_zero: bool = False, max_val: float = 100000.0) -> float:
    try:
        num = float(value)
    except (ValueError, TypeError) as exc:
        raise DemandForecastError(f"Invalid number for '{field_name}'") from exc
    if allow_zero:
        if num < 0.0:
            raise DemandForecastError(f"'{field_name}' cannot be negative")
    elif num <= 0.0:
        raise DemandForecastError(f"'{field_name}' must be > 0")
    if num > max_val:
        raise DemandForecastError(f"'{field_name}' exceeds maximum allowed ({max_val})")
    return num


def _to_int(value: Any, field_name: str, *, min_val: int = 0, max_val: int = 1000000) -> int:
    try:
        if isinstance(value, bool):
            raise ValueError("bool not allowed")
        num = int(value)
    except (ValueError, TypeError) as exc:
        raise DemandForecastError(f"Invalid integer for '{field_name}'") from exc
    if num < min_val or num > max_val:
        raise DemandForecastError(f"'{field_name}' must be between {min_val} and {max_val}")
    return num


def validate_service_level(raw_level: Any) -> float:
    if raw_level is None:
        return 0.95
    try:
        level = float(raw_level)
    except (ValueError, TypeError) as exc:
        raise DemandForecastError("Invalid service_level") from exc
    if level not in VALID_SERVICE_LEVELS:
        raise DemandForecastError(f"service_level must be one of {VALID_SERVICE_LEVELS}")
    return level


def validate_profile_payload(data: Dict[str, Any], *, partial: bool = False) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise DemandForecastError("JSON object payload required")

    cleaned: Dict[str, Any] = {}

    if not partial or 'sku' in data:
        sku = str(data.get('sku') or '').strip().upper()
        if len(sku) < 3 or len(sku) > 60:
            raise DemandForecastError("sku must be between 3 and 60 characters")
        cleaned['sku'] = sku

    if not partial or 'part_name' in data:
        part_name = str(data.get('part_name') or '').strip()
        if len(part_name) < 3 or len(part_name) > 180:
            raise DemandForecastError("part_name must be between 3 and 180 characters")
        cleaned['part_name'] = part_name

    if not partial or 'seasonal_category' in data:
        cat = str(data.get('seasonal_category') or '').strip().upper()
        if cat not in SEASONAL_CATEGORIES:
            raise DemandForecastError(f"seasonal_category must be one of {SEASONAL_CATEGORIES}")
        cleaned['seasonal_category'] = cat

    if not partial or 'warehouse_code' in data:
        wh = str(data.get('warehouse_code') or 'VJA-HUB-01').strip().upper()
        if len(wh) < 2 or len(wh) > 32:
            raise DemandForecastError("warehouse_code must be between 2 and 32 characters")
        cleaned['warehouse_code'] = wh

    if not partial or 'avg_daily_demand' in data:
        cleaned['avg_daily_demand'] = _to_float(
            data.get('avg_daily_demand'),
            'avg_daily_demand',
            allow_zero=False,
            max_val=50000.0,
        )

    if not partial or 'demand_std_dev' in data:
        raw_std = data.get('demand_std_dev')
        cleaned['demand_std_dev'] = _to_float(
            0.0 if raw_std is None else raw_std,
            'demand_std_dev',
            allow_zero=True,
            max_val=50000.0,
        )

    if not partial or 'lead_time_days' in data:
        cleaned['lead_time_days'] = _to_float(
            data.get('lead_time_days'),
            'lead_time_days',
            allow_zero=False,
            max_val=365.0,
        )

    if not partial or 'lead_time_std_dev' in data:
        raw_lt_std = data.get('lead_time_std_dev')
        cleaned['lead_time_std_dev'] = _to_float(
            0.0 if raw_lt_std is None else raw_lt_std,
            'lead_time_std_dev',
            allow_zero=True,
            max_val=180.0,
        )

    if not partial or 'unit_cost' in data:
        cleaned['unit_cost'] = _to_decimal(data.get('unit_cost'), 'unit_cost')

    if not partial or 'ordering_cost' in data:
        raw_ord = data.get('ordering_cost')
        cleaned['ordering_cost'] = _to_decimal(
            '500.00' if raw_ord is None else raw_ord,
            'ordering_cost',
        )

    if not partial or 'holding_rate_pct' in data:
        raw_hold = data.get('holding_rate_pct')
        hold = _to_decimal('20.00' if raw_hold is None else raw_hold, 'holding_rate_pct')
        if hold > Decimal('100.00'):
            raise DemandForecastError("'holding_rate_pct' cannot exceed 100.00")
        cleaned['holding_rate_pct'] = hold

    if not partial or 'current_on_hand' in data:
        raw_on_hand = data.get('current_on_hand')
        cleaned['current_on_hand'] = _to_int(
            0 if raw_on_hand is None else raw_on_hand,
            'current_on_hand',
            min_val=0,
            max_val=1000000,
        )

    if not partial or 'service_level' in data:
        cleaned['service_level'] = validate_service_level(data.get('service_level'))

    if 'active' in data:
        cleaned['active'] = bool(data.get('active'))

    return cleaned


def validate_stock_adjustment(data: Dict[str, Any], current_on_hand: int) -> int:
    if not isinstance(data, dict):
        raise DemandForecastError("JSON object payload required")
    if 'current_on_hand' in data and data['current_on_hand'] is not None:
        return _to_int(data['current_on_hand'], 'current_on_hand', min_val=0, max_val=1000000)
    if 'delta' in data and data['delta'] is not None:
        delta = _to_int(data['delta'], 'delta', min_val=-1000000, max_val=1000000)
        new_qty = current_on_hand + delta
        if new_qty < 0:
            raise DemandForecastError("Resulting current_on_hand cannot be negative")
        return new_qty
    raise DemandForecastError("Either 'current_on_hand' or 'delta' is required")


def validate_forecast_request(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise DemandForecastError("JSON object payload required")
    horizon = data.get('horizon_months')
    horizon_months = 12 if horizon is None else _to_int(horizon, 'horizon_months', min_val=1, max_val=12)
    return {'horizon_months': horizon_months}


def validate_proposal_decision(data: Dict[str, Any]) -> str:
    if not isinstance(data, dict):
        raise DemandForecastError("JSON object payload required")
    status = str(data.get('status') or '').strip().upper()
    if status not in REVIEWABLE_STATUSES:
        raise DemandForecastError(f"status must be one of {REVIEWABLE_STATUSES}")
    return status
