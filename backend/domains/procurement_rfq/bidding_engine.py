"""
FIXCONNECT - Procurement RFQ Weighted Quote Scoring & Rate Contract Engine
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List


TIER_QUALITY_BASE = {
    'TIER_1_OEM': 95.0,
    'AUTHORIZED_DIST': 84.0,
    'TIER_2_AFTERMARKET': 66.0,
}


def compute_landed_total(unit_price: Decimal, quantity: int, gst_pct: Decimal) -> Decimal:
    subtotal = unit_price * Decimal(quantity)
    tax = subtotal * (gst_pct / Decimal('100.00'))
    return (subtotal + tax).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def score_rfq_bids(
    bids: List[Dict[str, Any]],
    *,
    price_weight_pct: int,
    lead_time_weight_pct: int,
    quality_weight_pct: int,
) -> List[Dict[str, Any]]:
    """
    Computes multi-criteria weighted evaluation score (0..100) across vendor quotes:
    - Lowest unit price receives 100 normalized price points
    - Shortest lead time receives 100 normalized speed points
    - OEM tier + warranty months produce quality score capped at 100
    """
    if not bids:
        return []

    min_price = min(float(b['quoted_unit_price']) for b in bids)
    min_lead = min(int(b['lead_time_days']) for b in bids)

    scored = []
    for b in bids:
        u_price = max(0.01, float(b['quoted_unit_price']))
        l_days = max(1, int(b['lead_time_days']))
        price_score = (min_price / u_price) * 100.0
        lead_score = (min_lead / l_days) * 100.0
        base_q = TIER_QUALITY_BASE.get(b['oem_tier'], 70.0)
        warranty_bonus = min(10.0, float(b.get('warranty_months', 6)) * 0.5)
        quality_score = min(100.0, base_q + warranty_bonus)

        total_score = (
            price_score * (price_weight_pct / 100.0)
            + lead_score * (lead_time_weight_pct / 100.0)
            + quality_score * (quality_weight_pct / 100.0)
        )
        entry = dict(b)
        entry['weighted_score'] = round(total_score, 2)
        scored.append(entry)

    scored.sort(key=lambda item: (-item['weighted_score'], float(item['quoted_unit_price'])))
    return scored


def evaluate_contract_variance(spot_price: Decimal, contract_unit_price: Decimal) -> Dict[str, Any]:
    """Flags price variance if spot quote exceeds locked rate contract."""
    if contract_unit_price <= Decimal('0.00'):
        return {'variance_pct': 0.0, 'exceeds_contract': False}
    diff_pct = ((spot_price - contract_unit_price) / contract_unit_price) * Decimal('100')
    rounded = float(diff_pct.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
    return {
        'variance_pct': rounded,
        'exceeds_contract': rounded > 0.0,
        'savings_vs_spot': float((spot_price - contract_unit_price).quantize(Decimal('0.01'))),
    }
