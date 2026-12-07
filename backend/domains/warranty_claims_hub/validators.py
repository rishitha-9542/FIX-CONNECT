"""
FIXCONNECT - Warranty Claims Hub Validators & Policy Invariants
Enforces:
1. 30-day post-repair warranty coverage window.
2. INR 0.00 doorstep revisit inspection & labor fee invariant.
3. Technician rework liability ratio caps (<= 75.00%, and 0% for OEM/customer misuse).
4. Chargeback appeal window & adjudication adjustment bounds.
"""

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
from typing import Any

from backend.domains.warranty_claims_hub.models import (
    APPLIANCE_CATEGORIES,
    CHARGEBACK_STATUSES,
    CLUSTER_STATUSES,
    DISPATCH_STATUSES,
    FAULT_PARTIES,
    TIME_SLOTS,
)

WARRANTY_WINDOW_DAYS = 30
MAX_TECH_LIABILITY_PCT = Decimal('75.00')
MIN_SOLVENCY_FLOOR_DEFAULT = Decimal('10000.00')
APPEAL_WINDOW_DAYS = 7
ZERO_INR = Decimal('0.00')
MONTH_RE = re.compile(r'^\d{4}-(0[1-9]|1[0-2])$')

CLUSTER_TRANSITIONS = {
    'OPEN': {'INVESTIGATING', 'CAPA_TRIGGERED', 'RESOLVED'},
    'INVESTIGATING': {'CAPA_TRIGGERED', 'RESOLVED', 'OPEN'},
    'CAPA_TRIGGERED': {'RESOLVED', 'INVESTIGATING'},
    'RESOLVED': set(),
}

DISPATCH_TRANSITIONS = {
    'SCHEDULED': {'EN_ROUTE', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED'},
    'EN_ROUTE': {'IN_PROGRESS', 'COMPLETED', 'CANCELLED'},
    'IN_PROGRESS': {'COMPLETED', 'CANCELLED'},
    'COMPLETED': set(),
    'CANCELLED': set(),
}

CHARGEBACK_ADJUDICATION_TRANSITIONS = {
    'ASSESSED': {'WAIVED', 'UPHELD', 'PARTIAL_ADJUSTED', 'SETTLED'},
    'APPEALED': {'WAIVED', 'UPHELD', 'PARTIAL_ADJUSTED'},
    'UPHELD': {'SETTLED'},
    'PARTIAL_ADJUSTED': {'SETTLED'},
    'WAIVED': set(),
    'SETTLED': set(),
}


class WarrantyHubError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class WarrantyValidationError(WarrantyHubError):
    status_code = 400


class WarrantyNotFoundError(WarrantyHubError):
    status_code = 404


class WarrantyConflictError(WarrantyHubError):
    status_code = 409


class WarrantyPolicyError(WarrantyHubError):
    status_code = 400


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_decimal(
    value: Any,
    field: str,
    min_val: Decimal = ZERO_INR,
    max_val: Decimal | None = None,
    default: Decimal | None = None,
) -> Decimal:
    if value is None or (isinstance(value, str) and value.strip() == ''):
        if default is not None:
            return default.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        raise WarrantyValidationError(f"{field} is required.")
    if isinstance(value, bool):
        raise WarrantyValidationError(f"{field} must be a valid decimal.")
    try:
        dec = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise WarrantyValidationError(f"{field} must be a valid decimal.") from exc

    if not dec.is_finite():
        raise WarrantyValidationError(f"{field} must be finite.")
    if dec < min_val:
        raise WarrantyValidationError(f"{field} must be >= {min_val}.")
    if max_val is not None and dec > max_val:
        raise WarrantyValidationError(f"{field} must be <= {max_val}.")
    return dec.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def parse_int(
    value: Any,
    field: str,
    min_val: int = 1,
    max_val: int | None = None,
    default: int | None = None,
) -> int:
    if value is None or (isinstance(value, str) and value.strip() == ''):
        if default is not None:
            return default
        raise WarrantyValidationError(f"{field} is required.")
    if isinstance(value, bool):
        raise WarrantyValidationError(f"{field} must be an integer.")
    try:
        if isinstance(value, float) and not value.is_integer():
            raise ValueError("non-integer float")
        num = int(str(value).strip())
    except (ValueError, TypeError) as exc:
        raise WarrantyValidationError(f"{field} must be an integer.") from exc

    if num < min_val:
        raise WarrantyValidationError(f"{field} must be >= {min_val}.")
    if max_val is not None and num > max_val:
        raise WarrantyValidationError(f"{field} must be <= {max_val}.")
    return num


def validate_enum(value: Any, allowed: tuple[str, ...], field: str) -> str:
    if value is None or str(value).strip() == '':
        raise WarrantyValidationError(f"{field} is required.")
    norm = str(value).strip().upper()
    if norm not in allowed:
        raise WarrantyValidationError(f"Invalid {field} '{value}'. Allowed: {', '.join(allowed)}.")
    return norm


def validate_month(value: Any, field: str = 'period_month') -> str:
    cleaned = str(value or '').strip()
    if not MONTH_RE.match(cleaned):
        raise WarrantyValidationError(f"{field} must be in YYYY-MM format.")
    return cleaned


def parse_iso_datetime(value: Any, field: str, default_now: bool = False) -> datetime:
    if value is None or (isinstance(value, str) and value.strip() == ''):
        if default_now:
            return _utcnow()
        raise WarrantyValidationError(f"{field} is required in ISO-8601 format.")
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).replace(tzinfo=None) if value.tzinfo else value
    raw = str(value).strip()
    try:
        dt = datetime.fromisoformat(raw.replace('Z', '+00:00'))
    except ValueError as exc:
        raise WarrantyValidationError(f"{field} must be a valid ISO-8601 datetime.") from exc
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def parse_iso_date(value: Any, field: str, default_today: bool = False) -> date:
    if value is None or (isinstance(value, str) and value.strip() == ''):
        if default_today:
            return _utcnow().date()
        raise WarrantyValidationError(f"{field} is required in YYYY-MM-DD format.")
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    try:
        return date.fromisoformat(str(value).strip()[:10])
    except ValueError as exc:
        raise WarrantyValidationError(f"{field} must be a valid YYYY-MM-DD date.") from exc


def validate_warranty_window(repair_completed_at: Any, claim_filed_at: Any = None) -> dict:
    """Enforces the 30-day post-repair warranty window."""
    completed_dt = parse_iso_datetime(repair_completed_at, 'repair_completed_at')
    filed_dt = parse_iso_datetime(claim_filed_at, 'claim_filed_at', default_now=True)

    if filed_dt < completed_dt:
        raise WarrantyValidationError("claim_filed_at cannot precede repair_completed_at.")

    days_since_repair = (filed_dt - completed_dt).days
    if days_since_repair > WARRANTY_WINDOW_DAYS:
        raise WarrantyPolicyError(
            f"30-day warranty window expired ({days_since_repair} days since repair; max {WARRANTY_WINDOW_DAYS})."
        )

    return {
        'repair_completed_at': completed_dt,
        'claim_filed_at': filed_dt,
        'days_since_repair': days_since_repair,
        'days_remaining': max(0, WARRANTY_WINDOW_DAYS - days_since_repair),
        'is_eligible': True,
    }


def validate_zero_fee_revisit_invariant(payload: dict) -> None:
    """Strictly enforces INR 0.00 inspection & labor fees on warranty revisits."""
    for fee_field in ('inspection_fee_inr', 'labor_fee_inr'):
        if fee_field in payload and payload[fee_field] is not None and str(payload[fee_field]).strip() != '':
            fee_val = parse_decimal(payload[fee_field], fee_field, min_val=ZERO_INR)
            if fee_val != ZERO_INR:
                raise WarrantyPolicyError(
                    f"Zero-inspection-fee invariant violated: {fee_field} must be INR 0.00 on warranty revisits."
                )


def validate_tech_liability_ratio(ratio_pct: Any, fault_party: str = 'TECHNICIAN_WORKMANSHIP') -> Decimal:
    """Caps technician rework liability ratio at MAX_TECH_LIABILITY_PCT (75.00%) and 0% for non-tech faults."""
    dec = parse_decimal(ratio_pct, 'tech_liability_pct', min_val=ZERO_INR, max_val=Decimal('100.00'))
    norm_fault = validate_enum(fault_party, FAULT_PARTIES, 'fault_party')
    if norm_fault in ('OEM_SPARE_PART', 'CUSTOMER_MISUSE') and dec > ZERO_INR:
        raise WarrantyPolicyError(
            f"Technician rework liability ratio must be 0.00% when fault_party is {norm_fault}."
        )
    if dec > MAX_TECH_LIABILITY_PCT:
        raise WarrantyPolicyError(
            f"Technician rework liability ratio {dec}% exceeds statutory cap of {MAX_TECH_LIABILITY_PCT}%."
        )
    return dec


def validate_chargeback_appeal_bounds(chargeback, appeal_reason: Any, now: datetime | None = None) -> str:
    """Validates chargeback status, appeal deadline, and reason length."""
    if chargeback.status != 'ASSESSED':
        raise WarrantyConflictError(
            f"Only ASSESSED chargebacks can be appealed (current status: {chargeback.status})."
        )
    current_time = now or _utcnow()
    if current_time > chargeback.appeal_deadline_at:
        raise WarrantyPolicyError("Chargeback appeal window (7 days) has expired.")

    reason = str(appeal_reason or '').strip()
    if len(reason) < 10 or len(reason) > 1000:
        raise WarrantyValidationError("appeal_reason must be between 10 and 1000 characters.")
    return reason


def validate_chargeback_adjudication(
    chargeback,
    decision: Any,
    adjusted_amount: Any = None,
    notes: Any = '',
) -> dict:
    """Validates state transition and bounded adjudicated amount for technician rework chargebacks."""
    next_status = validate_enum(decision, CHARGEBACK_STATUSES, 'decision')
    allowed_next = CHARGEBACK_ADJUDICATION_TRANSITIONS.get(chargeback.status, set())
    if next_status not in allowed_next:
        raise WarrantyConflictError(
            f"Cannot transition chargeback from {chargeback.status} to {next_status}."
        )

    original_amt = Decimal(str(chargeback.chargeback_amount_inr or '0.00'))
    if next_status == 'PARTIAL_ADJUSTED':
        adj = parse_decimal(adjusted_amount, 'adjusted_amount_inr', min_val=Decimal('0.01'))
        if adj >= original_amt:
            raise WarrantyValidationError(
                f"PARTIAL_ADJUSTED amount ({adj}) must be strictly less than assessed chargeback ({original_amt})."
            )
    elif next_status == 'WAIVED':
        adj = ZERO_INR
    elif next_status == 'UPHELD':
        adj = original_amt
    else:  # SETTLED
        if chargeback.adjudicated_amount_inr is not None:
            adj = Decimal(str(chargeback.adjudicated_amount_inr))
        else:
            adj = original_amt

    clean_notes = str(notes or '').strip()[:1000]
    return {
        'next_status': next_status,
        'adjudicated_amount_inr': adj.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
        'adjudication_notes': clean_notes,
    }


def validate_reserve_pool_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise WarrantyValidationError("JSON object payload is required.")
    period_month = validate_month(payload.get('period_month'), 'period_month')
    appliance_category = validate_enum(payload.get('appliance_category'), APPLIANCE_CATEGORIES, 'appliance_category')
    opening_balance_inr = parse_decimal(
        payload.get('opening_balance_inr'),
        'opening_balance_inr',
        min_val=ZERO_INR,
    )
    minimum_solvency_floor_inr = parse_decimal(
        payload.get('minimum_solvency_floor_inr'),
        'minimum_solvency_floor_inr',
        min_val=Decimal('100.00'),
        default=MIN_SOLVENCY_FLOOR_DEFAULT,
    )
    note = str(payload.get('note') or 'Initial reserve pool allocation').strip()[:500]
    return {
        'period_month': period_month,
        'appliance_category': appliance_category,
        'opening_balance_inr': opening_balance_inr,
        'minimum_solvency_floor_inr': minimum_solvency_floor_inr,
        'note': note,
        'upsert': bool(payload.get('upsert', False)),
    }


def validate_cluster_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise WarrantyValidationError("JSON object payload is required.")
    appliance_category = validate_enum(payload.get('appliance_category'), APPLIANCE_CATEGORIES, 'appliance_category')
    if appliance_category == 'ALL':
        raise WarrantyValidationError("Defect cluster requires a specific appliance_category.")
    symptom = str(payload.get('symptom') or '').strip()
    if len(symptom) < 5 or len(symptom) > 255:
        raise WarrantyValidationError("symptom must be between 5 and 255 characters.")
    fault_party = validate_enum(
        payload.get('fault_party') or 'TECHNICIAN_WORKMANSHIP',
        FAULT_PARTIES,
        'fault_party',
    )
    booking_id = str(payload.get('booking_id') or '').strip()[:32]
    technician_id = (
        parse_int(payload['technician_id'], 'technician_id', min_val=1)
        if payload.get('technician_id') is not None
        else None
    )
    days_since_repair = parse_int(
        payload.get('days_since_repair'),
        'days_since_repair',
        min_val=0,
        max_val=WARRANTY_WINDOW_DAYS,
        default=0,
    )
    oem_part_sku = str(payload.get('oem_part_sku') or '').strip().upper()[:64] or None
    root_cause_label = str(payload.get('root_cause_label') or '').strip()[:160] or None
    return {
        'appliance_category': appliance_category,
        'symptom': symptom,
        'fault_party': fault_party,
        'booking_id': booking_id,
        'technician_id': technician_id,
        'days_since_repair': days_since_repair,
        'oem_part_sku': oem_part_sku,
        'root_cause_label': root_cause_label,
    }


def validate_revisit_dispatch_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise WarrantyValidationError("JSON object payload is required.")

    validate_zero_fee_revisit_invariant(payload)
    window = validate_warranty_window(payload.get('repair_completed_at'), payload.get('claim_filed_at'))

    original_booking_id = str(payload.get('original_booking_id') or '').strip()
    if not original_booking_id or len(original_booking_id) > 32:
        raise WarrantyValidationError("original_booking_id (1-32 chars) is required.")

    customer_id = parse_int(payload.get('customer_id'), 'customer_id', min_val=1)
    original_technician_id = parse_int(payload.get('original_technician_id'), 'original_technician_id', min_val=1)
    assigned_technician_id = parse_int(
        payload.get('assigned_technician_id', original_technician_id),
        'assigned_technician_id',
        min_val=1,
    )
    appliance_category = validate_enum(payload.get('appliance_category'), APPLIANCE_CATEGORIES, 'appliance_category')
    if appliance_category == 'ALL':
        raise WarrantyValidationError("Revisit dispatch requires a specific appliance_category.")

    symptom = str(payload.get('symptom') or '').strip()
    if len(symptom) < 5 or len(symptom) > 255:
        raise WarrantyValidationError("symptom must be between 5 and 255 characters.")

    scheduled_date = parse_iso_date(payload.get('scheduled_date'), 'scheduled_date', default_today=True)
    time_slot = validate_enum(payload.get('time_slot') or 'MORNING', TIME_SLOTS, 'time_slot')
    estimated_revisit_cost_inr = parse_decimal(
        payload.get('estimated_revisit_cost_inr'),
        'estimated_revisit_cost_inr',
        min_val=ZERO_INR,
        max_val=Decimal('100000.00'),
        default=Decimal('650.00'),
    )
    fault_party = validate_enum(
        payload.get('fault_party') or 'TECHNICIAN_WORKMANSHIP',
        FAULT_PARTIES,
        'fault_party',
    )

    custom_tech_pct = None
    if payload.get('tech_liability_pct') is not None and str(payload.get('tech_liability_pct')).strip() != '':
        custom_tech_pct = validate_tech_liability_ratio(payload['tech_liability_pct'], fault_party=fault_party)

    reserve_pool_id = (
        parse_int(payload['reserve_pool_id'], 'reserve_pool_id', min_val=1)
        if payload.get('reserve_pool_id') is not None and str(payload.get('reserve_pool_id')).strip() != ''
        else None
    )
    cluster_id = (
        parse_int(payload['cluster_id'], 'cluster_id', min_val=1)
        if payload.get('cluster_id') is not None and str(payload.get('cluster_id')).strip() != ''
        else None
    )

    return {
        'original_booking_id': original_booking_id,
        'warranty_claim_id': str(payload.get('warranty_claim_id') or '').strip()[:32] or None,
        'customer_id': customer_id,
        'original_technician_id': original_technician_id,
        'assigned_technician_id': assigned_technician_id,
        'appliance_category': appliance_category,
        'symptom': symptom,
        'repair_completed_at': window['repair_completed_at'],
        'claim_filed_at': window['claim_filed_at'],
        'days_since_repair': window['days_since_repair'],
        'scheduled_date': scheduled_date,
        'time_slot': time_slot,
        'estimated_revisit_cost_inr': estimated_revisit_cost_inr,
        'fault_party': fault_party,
        'custom_tech_pct': custom_tech_pct,
        'prior_repeat_count': parse_int(payload.get('prior_repeat_count'), 'prior_repeat_count', min_val=0, default=0),
        'has_oem_batch_defect': bool(payload.get('has_oem_batch_defect', False)),
        'customer_tamper_evidence': bool(payload.get('customer_tamper_evidence', False)),
        'oem_part_sku': str(payload.get('oem_part_sku') or '').strip().upper()[:64] or None,
        'reserve_pool_id': reserve_pool_id,
        'cluster_id': cluster_id,
        'auto_cluster': bool(payload.get('auto_cluster', True)),
    }


def validate_cluster_transition(current_status: str, next_status: str) -> str:
    target = validate_enum(next_status, CLUSTER_STATUSES, 'status')
    if target not in CLUSTER_TRANSITIONS.get(current_status, set()):
        raise WarrantyConflictError(f"Cluster transition '{current_status}' -> '{target}' is not allowed.")
    return target


def validate_dispatch_transition(current_status: str, next_status: str) -> str:
    target = validate_enum(next_status, DISPATCH_STATUSES, 'dispatch_status')
    if target not in DISPATCH_TRANSITIONS.get(current_status, set()):
        raise WarrantyConflictError(f"Dispatch transition '{current_status}' -> '{target}' is not allowed.")
    return target
