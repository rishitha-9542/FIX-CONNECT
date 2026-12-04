"""
FIXCONNECT - BI Cohorts Validators and Domain Exceptions
"""

import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

from backend.domains.bi_cohorts.models import (
    ACQUISITION_CHANNELS,
    APPLIANCE_CATEGORIES,
    HEALTH_GRADES,
)

MONTH_RE = re.compile(r'^\d{4}-(0[1-9]|1[0-2])$')
REF_RE = re.compile(r'^[A-Za-z0-9\-_]{4,64}$')


class BiCohortsError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class BiValidationError(BiCohortsError):
    status_code = 400


class BiNotFoundError(BiCohortsError):
    status_code = 404


class BiConflictError(BiCohortsError):
    status_code = 409


def validate_month(value: Any, field: str = 'period_month') -> str:
    cleaned = str(value or '').strip()
    if not MONTH_RE.match(cleaned):
        raise BiValidationError(f"{field} must be in YYYY-MM format.")
    return cleaned


def validate_enum(value: Any, allowed: tuple[str, ...], field: str) -> str:
    if value is None or str(value).strip() == '':
        raise BiValidationError(f"{field} is required.")
    norm = str(value).strip().upper()
    if norm not in allowed:
        raise BiValidationError(f"Invalid {field} '{value}'. Allowed: {', '.join(allowed)}.")
    return norm


def parse_decimal(
    value: Any,
    field: str,
    min_val: Decimal = Decimal('0.00'),
    max_val: Decimal | None = None,
    default: Decimal | None = None,
) -> Decimal:
    if value is None or (isinstance(value, str) and value.strip() == ''):
        if default is not None:
            return default.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        raise BiValidationError(f"{field} is required.")
    if isinstance(value, bool):
        raise BiValidationError(f"{field} must be a valid decimal.")
    try:
        dec = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise BiValidationError(f"{field} must be a valid decimal.") from exc

    if not dec.is_finite():
        raise BiValidationError(f"{field} must be finite.")
    if dec < min_val:
        raise BiValidationError(f"{field} must be >= {min_val}.")
    if max_val is not None and dec > max_val:
        raise BiValidationError(f"{field} must be <= {max_val}.")
    return dec.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def parse_int(
    value: Any,
    field: str,
    min_val: int = 0,
    max_val: int | None = None,
    default: int | None = None,
) -> int:
    if value is None or (isinstance(value, str) and value.strip() == ''):
        if default is not None:
            return default
        raise BiValidationError(f"{field} is required.")
    if isinstance(value, bool):
        raise BiValidationError(f"{field} must be an integer.")
    try:
        if isinstance(value, float) and not value.is_integer():
            raise ValueError("non-integer float")
        num = int(str(value).strip())
    except (ValueError, TypeError) as exc:
        raise BiValidationError(f"{field} must be an integer.") from exc

    if num < min_val:
        raise BiValidationError(f"{field} must be >= {min_val}.")
    if max_val is not None and num > max_val:
        raise BiValidationError(f"{field} must be <= {max_val}.")
    return num


def validate_optional_ref(value: Any, field: str) -> str | None:
    if value is None or str(value).strip() == '':
        return None
    cleaned = str(value).strip().upper()
    if not REF_RE.match(cleaned):
        raise BiValidationError(f"{field} must be 4-64 alphanumeric/hyphen/underscore characters.")
    return cleaned


def validate_cohort_snapshot_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise BiValidationError("JSON object payload is required.")

    cohort_month = validate_month(payload.get('cohort_month'), field='cohort_month')
    acquisition_channel = validate_enum(
        payload.get('acquisition_channel'),
        ACQUISITION_CHANNELS,
        'acquisition_channel',
    )
    initial_customers = parse_int(payload.get('initial_customers'), 'initial_customers', min_val=1, max_val=10000000)
    month_offset = parse_int(payload.get('month_offset'), 'month_offset', min_val=0, max_val=24)

    raw_retained = payload.get('retained_customers')
    if raw_retained is None and month_offset == 0:
        retained_customers = initial_customers
    else:
        retained_customers = parse_int(
            raw_retained,
            'retained_customers',
            min_val=0,
            max_val=initial_customers,
        )

    cumulative_revenue_inr = parse_decimal(
        payload.get('cumulative_revenue_inr'),
        'cumulative_revenue_inr',
        min_val=Decimal('0.00'),
    )
    acquisition_spend_inr = parse_decimal(
        payload.get('acquisition_spend_inr'),
        'acquisition_spend_inr',
        min_val=Decimal('0.00'),
        default=Decimal('0.00'),
    )
    gross_margin_pct = parse_decimal(
        payload.get('gross_margin_pct'),
        'gross_margin_pct',
        min_val=Decimal('0.01'),
        max_val=Decimal('100.00'),
        default=Decimal('100.00'),
    )
    snapshot_ref = validate_optional_ref(payload.get('snapshot_ref'), 'snapshot_ref')

    return {
        'snapshot_ref': snapshot_ref,
        'cohort_month': cohort_month,
        'acquisition_channel': acquisition_channel,
        'initial_customers': initial_customers,
        'month_offset': month_offset,
        'retained_customers': retained_customers,
        'cumulative_revenue_inr': cumulative_revenue_inr,
        'acquisition_spend_inr': acquisition_spend_inr,
        'gross_margin_pct': gross_margin_pct,
        'upsert': bool(payload.get('upsert', False)),
    }


def validate_waterfall_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise BiValidationError("JSON object payload is required.")

    period_month = validate_month(payload.get('period_month'), field='period_month')
    appliance_category = validate_enum(
        payload.get('appliance_category'),
        APPLIANCE_CATEGORIES,
        'appliance_category',
    )
    gross_billed_inr = parse_decimal(
        payload.get('gross_billed_inr'),
        'gross_billed_inr',
        min_val=Decimal('0.01'),
    )
    discounts_refunds_inr = parse_decimal(
        payload.get('discounts_refunds_inr'),
        'discounts_refunds_inr',
        min_val=Decimal('0.00'),
        max_val=gross_billed_inr,
        default=Decimal('0.00'),
    )
    parts_cogs_inr = parse_decimal(
        payload.get('parts_cogs_inr'),
        'parts_cogs_inr',
        min_val=Decimal('0.00'),
        default=Decimal('0.00'),
    )
    tech_payout_inr = parse_decimal(
        payload.get('tech_payout_inr'),
        'tech_payout_inr',
        min_val=Decimal('0.00'),
        default=Decimal('0.00'),
    )
    warranty_reserve_inr = parse_decimal(
        payload.get('warranty_reserve_inr'),
        'warranty_reserve_inr',
        min_val=Decimal('0.00'),
        default=Decimal('0.00'),
    )
    gateway_fees_inr = parse_decimal(
        payload.get('gateway_fees_inr'),
        'gateway_fees_inr',
        min_val=Decimal('0.00'),
        default=Decimal('0.00'),
    )
    waterfall_ref = validate_optional_ref(payload.get('waterfall_ref'), 'waterfall_ref')

    return {
        'waterfall_ref': waterfall_ref,
        'period_month': period_month,
        'appliance_category': appliance_category,
        'gross_billed_inr': gross_billed_inr,
        'discounts_refunds_inr': discounts_refunds_inr,
        'parts_cogs_inr': parts_cogs_inr,
        'tech_payout_inr': tech_payout_inr,
        'warranty_reserve_inr': warranty_reserve_inr,
        'gateway_fees_inr': gateway_fees_inr,
        'upsert': bool(payload.get('upsert', False)),
    }


def validate_tech_econ_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise BiValidationError("JSON object payload is required.")

    technician_id = parse_int(payload.get('technician_id'), 'technician_id', min_val=1)
    period_month = validate_month(payload.get('period_month'), field='period_month')
    jobs_completed = parse_int(payload.get('jobs_completed'), 'jobs_completed', min_val=1, max_val=100000)
    gross_revenue_inr = parse_decimal(
        payload.get('gross_revenue_inr'),
        'gross_revenue_inr',
        min_val=Decimal('0.00'),
    )
    incentive_payout_inr = parse_decimal(
        payload.get('incentive_payout_inr'),
        'incentive_payout_inr',
        min_val=Decimal('0.00'),
        default=Decimal('0.00'),
    )
    rework_cost_inr = parse_decimal(
        payload.get('rework_cost_inr'),
        'rework_cost_inr',
        min_val=Decimal('0.00'),
        default=Decimal('0.00'),
    )
    onboarding_cac_inr = parse_decimal(
        payload.get('onboarding_cac_inr'),
        'onboarding_cac_inr',
        min_val=Decimal('0.00'),
        default=Decimal('0.00'),
    )
    econ_ref = validate_optional_ref(payload.get('econ_ref'), 'econ_ref')

    return {
        'econ_ref': econ_ref,
        'technician_id': technician_id,
        'period_month': period_month,
        'jobs_completed': jobs_completed,
        'gross_revenue_inr': gross_revenue_inr,
        'incentive_payout_inr': incentive_payout_inr,
        'rework_cost_inr': rework_cost_inr,
        'onboarding_cac_inr': onboarding_cac_inr,
        'upsert': bool(payload.get('upsert', False)),
    }


__all__ = [
    'ACQUISITION_CHANNELS',
    'APPLIANCE_CATEGORIES',
    'HEALTH_GRADES',
    'BiCohortsError',
    'BiValidationError',
    'BiNotFoundError',
    'BiConflictError',
    'validate_month',
    'validate_enum',
    'parse_decimal',
    'parse_int',
    'validate_cohort_snapshot_payload',
    'validate_waterfall_payload',
    'validate_tech_econ_payload',
]
