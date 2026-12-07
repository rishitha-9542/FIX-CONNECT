"""
FIXCONNECT - Quote Negotiation Validators & Guardrails
Enforces:
- Tier comparison & multi-tier payload validation
- Counter-offer discount floor/ceiling & COGS margin guardrails
- Strict 18% GST bounds & INR 0.00 booking fee enforcement
- INR 199.00 doorstep inspection fee protection on defer/reject
- Quote bundle expiry & negotiation round limits
"""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

from backend.domains.quote_negotiation.models import (
    BUNDLE_STATUSES,
    TIER_CODES,
)
from backend.domains.quote_negotiation.quote_pricing_engine import (
    BOOKING_FEE_INR,
    GST_RATE_PCT,
    HARD_FLOOR_MARGIN_PCT,
    INSPECTION_FEE_INR,
    MAX_BUNDLE_DISCOUNT_PCT,
    TIER_PROFILES,
    ZERO,
    analyze_counter_offer_feasibility,
)


class QuoteNegotiationError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None, errors: list | None = None):
        super().__init__(message)
        self.message = message
        self.errors = errors
        if status_code is not None:
            self.status_code = status_code


class QuoteValidationError(QuoteNegotiationError):
    status_code = 400


class QuoteForbiddenError(QuoteNegotiationError):
    status_code = 403


class QuoteNotFoundError(QuoteNegotiationError):
    status_code = 404


class QuoteConflictError(QuoteNegotiationError):
    status_code = 409


class QuoteGuardrailError(QuoteNegotiationError):
    status_code = 422


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_decimal(
    value: Any,
    field: str,
    min_val: Decimal = ZERO,
    max_val: Decimal | None = None,
    default: Decimal | None = None,
) -> Decimal:
    if value is None or (isinstance(value, str) and value.strip() == ''):
        if default is not None:
            return default.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        raise QuoteValidationError(f"{field} is required.")
    if isinstance(value, bool):
        raise QuoteValidationError(f"{field} must be a valid number.")
    try:
        dec = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise QuoteValidationError(f"{field} must be a valid decimal.") from exc

    if not dec.is_finite():
        raise QuoteValidationError(f"{field} must be finite.")
    if dec < min_val:
        raise QuoteValidationError(f"{field} must be >= {min_val}.")
    if max_val is not None and dec > max_val:
        raise QuoteValidationError(f"{field} must be <= {max_val}.")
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
        raise QuoteValidationError(f"{field} is required.")
    if isinstance(value, bool):
        raise QuoteValidationError(f"{field} must be an integer.")
    try:
        if isinstance(value, float) and not value.is_integer():
            raise ValueError("non-integer float")
        num = int(str(value).strip())
    except (ValueError, TypeError) as exc:
        raise QuoteValidationError(f"{field} must be an integer.") from exc

    if num < min_val:
        raise QuoteValidationError(f"{field} must be >= {min_val}.")
    if max_val is not None and num > max_val:
        raise QuoteValidationError(f"{field} must be <= {max_val}.")
    return num


def validate_enum(value: Any, allowed: tuple[str, ...], field: str) -> str:
    if value is None or str(value).strip() == '':
        raise QuoteValidationError(f"{field} is required.")
    norm = str(value).strip().upper()
    if norm not in allowed:
        raise QuoteValidationError(f"Invalid {field} '{value}'. Allowed: {', '.join(allowed)}.")
    return norm


def validate_gst_bounds(gst_rate_pct: Any, taxable_subtotal_inr: Decimal, gst_amount_inr: Decimal) -> None:
    """Validates strict 18% GST rate and computed GST mathematical bounds."""
    rate = parse_decimal(gst_rate_pct, 'gst_rate_pct', min_val=ZERO, max_val=Decimal('28.00'))
    if rate != GST_RATE_PCT:
        raise QuoteValidationError(
            f"gst_rate_pct must be strictly {GST_RATE_PCT}% per Indian repair service tax rules."
        )
    expected_gst = (taxable_subtotal_inr * GST_RATE_PCT / Decimal('100.00')).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    )
    if abs(gst_amount_inr - expected_gst) > Decimal('0.02'):
        raise QuoteValidationError(
            f"GST calculation mismatch: expected {expected_gst}, got {gst_amount_inr}."
        )


def validate_inspection_fee_protection(
    inspection_fee_inr: Any = None,
    waive_inspection_fee: Any = False,
) -> Decimal:
    """
    Protects FixConnect's INR 199.00 doorstep inspection fee on defer/reject
    and ensures booking fee remains INR 0.00.
    """
    if bool(waive_inspection_fee):
        raise QuoteGuardrailError(
            "Doorstep inspection fee (INR 199.00) cannot be waived on repair deferral or rejection."
        )
    if inspection_fee_inr is not None and str(inspection_fee_inr).strip() != '':
        fee = parse_decimal(inspection_fee_inr, 'inspection_fee_inr', min_val=ZERO)
        if fee != INSPECTION_FEE_INR:
            raise QuoteGuardrailError(
                f"Doorstep inspection fee is strictly protected at INR {INSPECTION_FEE_INR} (got {fee})."
            )
    return INSPECTION_FEE_INR


def validate_bundle_expiry(expires_at: datetime, now: datetime | None = None) -> None:
    """Ensures quote bundle has not expired prior to negotiation or locking."""
    ref_now = now or _utcnow()
    if expires_at is None:
        raise QuoteValidationError("Bundle expiry timestamp is missing.")
    if ref_now > expires_at:
        raise QuoteConflictError("Quote bundle has expired. Request a refreshed technician quote.")


def validate_create_bundle_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise QuoteValidationError("JSON object payload is required.")

    booking_id = str(payload.get('booking_id') or '').strip()
    if not booking_id:
        raise QuoteValidationError("booking_id is required.")

    if 'booking_fee_inr' in payload and payload.get('booking_fee_inr') is not None:
        bf = parse_decimal(payload.get('booking_fee_inr'), 'booking_fee_inr', min_val=ZERO)
        if bf != BOOKING_FEE_INR:
            raise QuoteValidationError("FixConnect booking_fee_inr must strictly be 0.00.")

    if 'inspection_fee_inr' in payload and payload.get('inspection_fee_inr') is not None:
        inf = parse_decimal(payload.get('inspection_fee_inr'), 'inspection_fee_inr', min_val=ZERO)
        if inf != INSPECTION_FEE_INR:
            raise QuoteValidationError(f"inspection_fee_inr must strictly be {INSPECTION_FEE_INR}.")

    if 'gst_rate_pct' in payload and payload.get('gst_rate_pct') is not None:
        gst_rate = parse_decimal(payload.get('gst_rate_pct'), 'gst_rate_pct', min_val=ZERO)
        if gst_rate != GST_RATE_PCT:
            raise QuoteValidationError(f"gst_rate_pct must strictly be {GST_RATE_PCT}%.")

    diagnosis_summary = str(payload.get('diagnosis_summary') or '').strip()
    if len(diagnosis_summary) < 5:
        raise QuoteValidationError("diagnosis_summary must be at least 5 characters.")

    parts_count = parse_int(payload.get('parts_count'), 'parts_count', min_val=1, max_val=25, default=1)
    expires_in_hours = parse_int(
        payload.get('expires_in_hours'), 'expires_in_hours', min_val=1, max_val=168, default=48
    )
    max_rounds = parse_int(
        payload.get('max_negotiation_rounds'), 'max_negotiation_rounds', min_val=1, max_val=5, default=3
    )

    oem_parts = parse_decimal(
        payload.get('oem_base_parts_cost_inr', payload.get('base_parts_cost_inr')),
        'oem_base_parts_cost_inr',
        min_val=Decimal('1.00'),
        max_val=Decimal('500000.00'),
    )
    labor_cost = parse_decimal(
        payload.get('labor_cost_inr'),
        'labor_cost_inr',
        min_val=ZERO,
        max_val=Decimal('200000.00'),
        default=Decimal('350.00'),
    )

    oem_cogs = None
    if payload.get('oem_wholesale_cogs_inr') is not None:
        oem_cogs = parse_decimal(
            payload.get('oem_wholesale_cogs_inr'),
            'oem_wholesale_cogs_inr',
            min_val=ZERO,
            max_val=oem_parts + labor_cost,
        )

    tier_overrides: dict[str, dict] = {}
    raw_tiers = payload.get('tiers')
    if raw_tiers is not None:
        if not isinstance(raw_tiers, list) or len(raw_tiers) < 2:
            raise QuoteValidationError(
                "When specifying custom tiers, provide at least 2 distinct tiers for side-by-side comparison."
            )
        seen_codes = set()
        for entry in raw_tiers:
            if not isinstance(entry, dict):
                raise QuoteValidationError("Each tier entry must be an object.")
            code = validate_enum(entry.get('tier_code'), TIER_CODES, 'tier_code')
            if code in seen_codes:
                raise QuoteValidationError(f"Duplicate tier_code '{code}' in bundle.")
            seen_codes.add(code)

            ov: dict[str, Any] = {}
            if entry.get('base_parts_cost_inr') is not None:
                ov['base_parts_cost_inr'] = parse_decimal(
                    entry.get('base_parts_cost_inr'), f'{code}.base_parts_cost_inr', min_val=ZERO
                )
            if entry.get('labor_cost_inr') is not None:
                ov['labor_cost_inr'] = parse_decimal(
                    entry.get('labor_cost_inr'), f'{code}.labor_cost_inr', min_val=ZERO
                )
            if entry.get('bundle_discount_pct') is not None:
                ov['bundle_discount_pct'] = parse_decimal(
                    entry.get('bundle_discount_pct'),
                    f'{code}.bundle_discount_pct',
                    min_val=ZERO,
                    max_val=MAX_BUNDLE_DISCOUNT_PCT,
                )
            if entry.get('wholesale_cogs_inr') is not None:
                ov['wholesale_cogs_inr'] = parse_decimal(
                    entry.get('wholesale_cogs_inr'), f'{code}.wholesale_cogs_inr', min_val=ZERO
                )
            if entry.get('warranty_days') is not None:
                ov['warranty_days'] = parse_int(
                    entry.get('warranty_days'), f'{code}.warranty_days', min_val=7, max_val=730
                )
            if entry.get('estimated_turnaround_hours') is not None:
                ov['estimated_turnaround_hours'] = parse_int(
                    entry.get('estimated_turnaround_hours'),
                    f'{code}.estimated_turnaround_hours',
                    min_val=1,
                    max_val=336,
                )
            if 'is_recommended' in entry:
                ov['is_recommended'] = bool(entry.get('is_recommended'))
            if entry.get('parts_description'):
                ov['parts_description'] = str(entry.get('parts_description')).strip()[:500]
            tier_overrides[code] = ov

    return {
        'booking_id': booking_id,
        'appliance_category': str(payload.get('appliance_category') or '').strip(),
        'diagnosis_summary': diagnosis_summary,
        'parts_count': parts_count,
        'oem_base_parts_cost_inr': oem_parts,
        'labor_cost_inr': labor_cost,
        'oem_wholesale_cogs_inr': oem_cogs,
        'expires_in_hours': expires_in_hours,
        'max_negotiation_rounds': max_rounds,
        'tier_overrides': tier_overrides,
        'custom_tier_codes': list(tier_overrides.keys()) if tier_overrides else list(TIER_CODES),
    }


def validate_tier_comparison_tiers(tiers: list) -> None:
    """Validates that a bundle has at least 2 distinct comparable tiers."""
    if not tiers or len(tiers) < 2:
        raise QuoteValidationError("Side-by-side comparison requires at least 2 option tiers.")
    codes = [t.tier_code if hasattr(t, 'tier_code') else t.get('tier_code') for t in tiers]
    if len(codes) != len(set(codes)):
        raise QuoteValidationError("Comparison tiers must have unique tier codes.")


def validate_counter_offer_payload(
    tier,
    payload: dict,
    enforce_guardrails: bool = True,
) -> dict:
    """
    Validates counter-offer inputs and computes margin feasibility against floor/ceiling guardrails.
    """
    if not isinstance(payload, dict):
        raise QuoteValidationError("JSON object payload is required.")

    proposed_subtotal = None
    requested_discount_pct = None

    if payload.get('proposed_subtotal_inr') is not None:
        proposed_subtotal = parse_decimal(
            payload.get('proposed_subtotal_inr'),
            'proposed_subtotal_inr',
            min_val=Decimal('1.00'),
        )
    elif payload.get('requested_discount_pct') is not None:
        requested_discount_pct = parse_decimal(
            payload.get('requested_discount_pct'),
            'requested_discount_pct',
            min_val=Decimal('0.50'),
            max_val=Decimal('90.00'),
        )
    else:
        raise QuoteValidationError(
            "Provide either proposed_subtotal_inr or requested_discount_pct for counter-offer."
        )

    pre_counter_subtotal = (
        Decimal(str(tier.net_parts_cost_inr)) + Decimal(str(tier.labor_cost_inr))
    ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    if proposed_subtotal is not None and proposed_subtotal > pre_counter_subtotal:
        raise QuoteValidationError(
            f"proposed_subtotal_inr ({proposed_subtotal}) cannot exceed pre-negotiation subtotal ({pre_counter_subtotal})."
        )

    analysis = analyze_counter_offer_feasibility(
        tier_code=tier.tier_code,
        pre_counter_subtotal_inr=pre_counter_subtotal,
        wholesale_cogs_inr=Decimal(str(tier.wholesale_cogs_inr)),
        proposed_subtotal_inr=proposed_subtotal,
        requested_discount_pct=requested_discount_pct,
        apply_inspection_offset=True,
    )

    if enforce_guardrails and not analysis['is_feasible']:
        tier_max = TIER_PROFILES[tier.tier_code]['max_counter_discount_pct']
        raise QuoteGuardrailError(
            f"Counter-offer violates margin guardrail: requested {analysis['requested_discount_pct']}% discount "
            f"(tier ceiling {tier_max}%) yields {analysis['projected_margin_pct']}% margin "
            f"(hard floor {HARD_FLOOR_MARGIN_PCT}% / COGS INR {tier.wholesale_cogs_inr})."
        )

    validate_gst_bounds(GST_RATE_PCT, analysis['proposed_subtotal_inr'], analysis['proposed_gst_inr'])

    note = str(payload.get('note') or payload.get('customer_note') or '').strip()[:500]
    return {
        'analysis': analysis,
        'note': note or None,
    }


def validate_technician_response_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise QuoteValidationError("JSON object payload is required.")
    action = validate_enum(payload.get('action'), ('ACCEPT', 'REVISE', 'REJECT'), 'action')
    note = str(payload.get('note') or payload.get('technician_response_note') or '').strip()[:500]
    revised_subtotal = None
    revised_discount_pct = None
    if action == 'REVISE':
        if payload.get('revised_subtotal_inr') is not None:
            revised_subtotal = parse_decimal(
                payload.get('revised_subtotal_inr'), 'revised_subtotal_inr', min_val=Decimal('1.00')
            )
        elif payload.get('revised_discount_pct') is not None:
            revised_discount_pct = parse_decimal(
                payload.get('revised_discount_pct'),
                'revised_discount_pct',
                min_val=Decimal('0.00'),
                max_val=Decimal('50.00'),
            )
        else:
            raise QuoteValidationError(
                "REVISE action requires revised_subtotal_inr or revised_discount_pct."
            )
    return {
        'action': action,
        'note': note or None,
        'revised_subtotal_inr': revised_subtotal,
        'revised_discount_pct': revised_discount_pct,
    }


def validate_defer_payload(payload: dict) -> dict:
    payload = payload if isinstance(payload, dict) else {}
    decision = validate_enum(payload.get('decision', 'DEFER'), ('DEFER', 'REJECT'), 'decision')
    protected_fee = validate_inspection_fee_protection(
        inspection_fee_inr=payload.get('inspection_fee_inr'),
        waive_inspection_fee=payload.get('waive_inspection_fee', False),
    )
    reason = str(payload.get('reason') or payload.get('notes') or '').strip()[:500]
    return {
        'decision': decision,
        'protected_inspection_fee_inr': protected_fee,
        'reason': reason or None,
    }


def validate_bundle_status_filter(status: str | None) -> str | None:
    if not status:
        return None
    return validate_enum(status, BUNDLE_STATUSES, 'status')
