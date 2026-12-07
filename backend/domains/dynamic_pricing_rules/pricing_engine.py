"""
FIXCONNECT - Dynamic Pricing Multiplier & Invariant Quote Engine
Guarantees INR 0 booking fee and <= INR 199 doorstep inspection fee.
"""

BOOKING_FEE_INVARIANT_INR = 0.0
DOORSTEP_INSPECTION_CAP_INR = 199.0


def evaluate_quote_breakdown(
    *,
    base_labor_inr: float,
    requested_inspection_inr: float = DOORSTEP_INSPECTION_CAP_INR,
    rule_multiplier: float = 1.0,
    rule_flat_rebate_inr: float = 0.0,
    rule_max_inspection_inr: float = DOORSTEP_INSPECTION_CAP_INR,
    surge_override_cap: float | None = None,
    voucher_discount_pct: float = 0.0,
    voucher_max_discount_inr: float = 0.0,
    voucher_min_labor_inr: float = 0.0,
) -> dict:
    """Compute transparent itemized estimate while honoring all platform pricing caps."""
    effective_multiplier = float(rule_multiplier)
    if surge_override_cap is not None:
        effective_multiplier = min(effective_multiplier, float(surge_override_cap))
    effective_multiplier = round(max(0.5, min(effective_multiplier, 2.5)), 3)

    adjusted_labor = round(float(base_labor_inr) * effective_multiplier, 2)
    capped_inspection = round(
        min(
            max(0.0, float(requested_inspection_inr)),
            float(rule_max_inspection_inr),
            DOORSTEP_INSPECTION_CAP_INR,
        ),
        2,
    )

    voucher_rebate = 0.0
    if voucher_discount_pct > 0 and adjusted_labor >= float(voucher_min_labor_inr):
        voucher_rebate = min(
            round(adjusted_labor * (float(voucher_discount_pct) / 100.0), 2),
            float(voucher_max_discount_inr),
        )

    total_rebate = round(min(adjusted_labor, float(rule_flat_rebate_inr) + voucher_rebate), 2)
    net_labor = round(max(0.0, adjusted_labor - total_rebate), 2)
    final_estimate = round(net_labor + capped_inspection + BOOKING_FEE_INVARIANT_INR, 2)

    return {
        'booking_fee_inr': BOOKING_FEE_INVARIANT_INR,
        'inspection_fee_inr': capped_inspection,
        'applied_multiplier': effective_multiplier,
        'adjusted_labor_inr': adjusted_labor,
        'rebate_inr': total_rebate,
        'net_labor_inr': net_labor,
        'final_estimate_inr': final_estimate,
    }
