"""
FIXCONNECT - Dock AQL Sampling, Lot Verdict & Bin Putaway Engine
"""

from decimal import Decimal
from typing import Dict, Any


def compute_aql_sample_size(lot_qty: int) -> int:
    """Computes ISO 2859-1 general inspection Level II sample size capped at lot quantity."""
    if lot_qty <= 0:
        return 0
    if lot_qty <= 8:
        sample = lot_qty
    elif lot_qty <= 25:
        sample = 5
    elif lot_qty <= 90:
        sample = 13
    elif lot_qty <= 280:
        sample = 32
    else:
        sample = 50
    return min(lot_qty, sample)


def evaluate_dock_qc_lot(
    *,
    received_qty: int,
    sample_size: int,
    defects_found: int,
    aql_threshold_pct: float = 2.5,
) -> Dict[str, Any]:
    """Determines defect rate, lot verdict, and accepted/rejected split."""
    effective_sample = max(1, min(sample_size, max(1, received_qty)))
    if defects_found > effective_sample:
        defects_found = effective_sample

    defect_rate = round((defects_found / effective_sample) * 100.0, 2)
    if defect_rate <= aql_threshold_pct:
        verdict = 'PASS_ACCEPT_ALL'
        accepted = received_qty
        rejected = 0
    elif defect_rate <= aql_threshold_pct * 3.0:
        verdict = 'CONDITIONAL_SORT'
        rejected = max(defects_found, int(round(received_qty * (defect_rate / 100.0))))
        accepted = max(0, received_qty - rejected)
    else:
        verdict = 'FAIL_REJECT_LOT'
        accepted = 0
        rejected = received_qty

    return {
        'sample_size': effective_sample,
        'defects_found': defects_found,
        'defect_rate_pct': defect_rate,
        'lot_verdict': verdict,
        'accepted_qty': accepted,
        'rejected_qty': rejected,
    }


def compute_variance_amount(discrepancy_qty: int, unit_cost: Decimal) -> Decimal:
    return (Decimal(max(0, discrepancy_qty)) * unit_cost).quantize(Decimal('0.01'))
