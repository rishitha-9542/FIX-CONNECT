"""
FIXCONNECT - 3-Way Match Variance & Substitution Scoring Engine
"""

TOLERANCE_EXACT_INR = 5.0
TOLERANCE_MINOR_PCT = 2.0


def evaluate_three_way_match(po_amount_inr: float, grn_amount_inr: float, invoice_amount_inr: float) -> dict:
    """Compare PO, Goods Receipt Note (GRN), and Vendor Invoice amounts."""
    po_val = float(po_amount_inr)
    grn_val = float(grn_amount_inr)
    inv_val = float(invoice_amount_inr)

    max_spread = max(abs(po_val - inv_val), abs(grn_val - inv_val), abs(po_val - grn_val))
    variance_pct = round((max_spread / max(po_val, 1.0)) * 100.0, 2)

    if max_spread <= TOLERANCE_EXACT_INR:
        status = 'MATCHED'
    elif variance_pct <= TOLERANCE_MINOR_PCT:
        status = 'MINOR_VARIANCE'
    else:
        status = 'HOLD_FOR_REVIEW'

    return {
        'variance_inr': round(inv_val - grn_val, 2),
        'max_spread_inr': round(max_spread, 2),
        'variance_pct': variance_pct,
        'match_status': status,
    }


def is_substitution_acceptable(primary_cost_inr: float, alternate_cost_inr: float, delta_limit_pct: float) -> bool:
    if primary_cost_inr <= 0:
        return False
    pct_diff = ((float(alternate_cost_inr) - float(primary_cost_inr)) / float(primary_cost_inr)) * 100.0
    return pct_diff <= float(delta_limit_pct)
