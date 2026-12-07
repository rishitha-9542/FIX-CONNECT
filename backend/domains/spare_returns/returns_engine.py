"""
FIXCONNECT - Spare Returns Grading & Restocking Credit Engine
"""

GRADE_RESTOCK_FEE_PCT = {
    'A_SEALED': 0.0,
    'B_OPEN_BOX': 10.0,
    'DAMAGED': 50.0,
}


def compute_credit_memo_amounts(
    *,
    qty_returned: int,
    unit_cost_inr: float,
    condition_grade: str,
    return_reason: str,
) -> dict:
    """DOA manufacturer defects carry 0% restocking fee; otherwise apply grade fee."""
    gross = round(float(qty_returned) * float(unit_cost_inr), 2)
    if return_reason == 'DEFECTIVE_DOA':
        fee_pct = 0.0
    else:
        fee_pct = GRADE_RESTOCK_FEE_PCT.get(condition_grade, 15.0)
    fee_inr = round(gross * (fee_pct / 100.0), 2)
    net_credit = round(max(0.0, gross - fee_inr), 2)
    return {
        'gross_value_inr': gross,
        'restock_fee_pct': fee_pct,
        'restocking_fee_inr': fee_inr,
        'net_credit_inr': net_credit,
    }
