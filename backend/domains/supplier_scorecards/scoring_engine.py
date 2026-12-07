"""
FIXCONNECT - Supplier Scorecard Quantitative Scoring & Auto-Downgrade Engine

Weights:
- On-Time Delivery (OTD) %       : 40%
- Defect PPM inverse curve       : 35%  (0 PPM -> 100 pts, >= 25000 PPM -> 0 pts)
- Invoice Accuracy %             : 15%
- KYC Verified                   : 10%  (100 pts if verified else 0 pts)
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Iterable, List


WEIGHT_OTD = Decimal('0.40')
WEIGHT_PPM = Decimal('0.35')
WEIGHT_INVOICE = Decimal('0.15')
WEIGHT_KYC = Decimal('0.10')

CRITICAL_PPM_LIMIT = Decimal('25000.00')
CRITICAL_SCORE_LIMIT = Decimal('50.00')
TWO_DP = Decimal('0.01')


def _q2(val: Decimal) -> Decimal:
    return val.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def compute_otd_pct(on_time_orders: int, total_orders: int) -> Decimal:
    """Computes On-Time Delivery percentage in [0.00, 100.00]."""
    if total_orders <= 0:
        raise ValueError("total_orders must be > 0")
    raw = (Decimal(on_time_orders) / Decimal(total_orders)) * Decimal('100')
    return _q2(raw)


def compute_defect_ppm(defective_units: int, units_supplied: int) -> Decimal:
    """Computes Defect Parts Per Million: (defective_units / units_supplied) * 1,000,000."""
    if units_supplied <= 0:
        raise ValueError("units_supplied must be > 0")
    raw = (Decimal(defective_units) / Decimal(units_supplied)) * Decimal('1000000')
    return _q2(raw)


def compute_ppm_inverse_score(defect_ppm: Decimal) -> Decimal:
    """
    Inverse defect curve mapping PPM in [0, 25000] to [100.00, 0.00].
    Any PPM >= 25000 yields 0.00.
    """
    ppm = Decimal(str(defect_ppm))
    if ppm <= Decimal('0'):
        return Decimal('100.00')
    if ppm >= CRITICAL_PPM_LIMIT:
        return Decimal('0.00')
    score = Decimal('100.00') * (Decimal('1') - (ppm / CRITICAL_PPM_LIMIT))
    return _q2(max(Decimal('0.00'), min(Decimal('100.00'), score)))


def compute_composite_score(
    otd_pct: Decimal,
    defect_ppm: Decimal,
    invoice_accuracy_pct: Decimal,
    kyc_verified: bool,
) -> Decimal:
    """
    Computes weighted composite supplier score in [0.00, 100.00]:
      40% OTD + 35% PPM inverse + 15% Invoice Accuracy + 10% KYC verified.
    """
    otd = Decimal(str(otd_pct))
    inv = Decimal(str(invoice_accuracy_pct))
    ppm_component = compute_ppm_inverse_score(Decimal(str(defect_ppm)))
    kyc_component = Decimal('100.00') if kyc_verified else Decimal('0.00')

    composite = (
        otd * WEIGHT_OTD
        + ppm_component * WEIGHT_PPM
        + inv * WEIGHT_INVOICE
        + kyc_component * WEIGHT_KYC
    )
    return _q2(max(Decimal('0.00'), min(Decimal('100.00'), composite)))


def determine_rating_grade(composite_score: Decimal) -> str:
    """Maps composite score [0..100] to rating grade A_PLUS / A / B / C / FAIL."""
    score = Decimal(str(composite_score))
    if score >= Decimal('90.00'):
        return 'A_PLUS'
    if score >= Decimal('80.00'):
        return 'A'
    if score >= Decimal('65.00'):
        return 'B'
    if score >= Decimal('50.00'):
        return 'C'
    return 'FAIL'


def evaluate_delivery_metric(
    *,
    total_orders: int,
    on_time_orders: int,
    units_supplied: int,
    defective_units: int,
    invoice_accuracy_pct: Decimal,
    kyc_verified: bool,
) -> Dict[str, Any]:
    """Computes full quantitative scorecard metrics and rating grade for a delivery period."""
    otd_pct = compute_otd_pct(on_time_orders, total_orders)
    defect_ppm = compute_defect_ppm(defective_units, units_supplied)
    ppm_inverse_score = compute_ppm_inverse_score(defect_ppm)
    composite_score = compute_composite_score(
        otd_pct=otd_pct,
        defect_ppm=defect_ppm,
        invoice_accuracy_pct=invoice_accuracy_pct,
        kyc_verified=kyc_verified,
    )
    rating_grade = determine_rating_grade(composite_score)

    return {
        'otd_pct': otd_pct,
        'defect_ppm': defect_ppm,
        'ppm_inverse_score': ppm_inverse_score,
        'composite_score': composite_score,
        'rating_grade': rating_grade,
    }


def _is_critical_breach(metric: Dict[str, Any]) -> bool:
    score = Decimal(str(metric['composite_score']))
    ppm = Decimal(str(metric['defect_ppm']))
    return score < CRITICAL_SCORE_LIMIT or ppm > CRITICAL_PPM_LIMIT


def determine_tier_transition(
    current_tier: str,
    recent_metrics_desc: Iterable[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Evaluates supplier tier auto-downgrade rules from newest-first period metrics:
    - If already BLACKLISTED, stays BLACKLISTED.
    - If 2+ consecutive latest periods have composite_score < 50 OR defect_ppm > 25000,
      auto-downgrades supplier to BLACKLISTED.
    - Else if latest period rating_grade is 'C' or 'FAIL' (or single-period PPM > 25000),
      auto-downgrades supplier to PROBATION.
    """
    metrics: List[Dict[str, Any]] = sorted(
        recent_metrics_desc,
        key=lambda m: str(m.get('period_month', '')),
        reverse=True,
    )
    if not metrics:
        return {
            'previous_tier': current_tier,
            'new_tier': current_tier,
            'downgraded': False,
            'reason': None,
            'capa_recommended': False,
        }

    if current_tier == 'BLACKLISTED':
        return {
            'previous_tier': current_tier,
            'new_tier': 'BLACKLISTED',
            'downgraded': False,
            'reason': 'Supplier remains BLACKLISTED',
            'capa_recommended': True,
        }

    # Count leading consecutive critical breach periods from most recent period
    consecutive_critical = 0
    for item in metrics:
        if _is_critical_breach(item):
            consecutive_critical += 1
        else:
            break

    latest = metrics[0]
    latest_grade = latest['rating_grade']

    if consecutive_critical >= 2:
        reason = (
            f"Auto-blacklisted after {consecutive_critical} consecutive critical periods "
            f"(score < 50 or defect PPM > 25000; latest {latest['period_month']}: "
            f"score={latest['composite_score']}, ppm={latest['defect_ppm']})"
        )
        return {
            'previous_tier': current_tier,
            'new_tier': 'BLACKLISTED',
            'downgraded': True,
            'reason': reason,
            'capa_recommended': True,
        }

    if latest_grade in ('C', 'FAIL') or _is_critical_breach(latest):
        new_tier = 'PROBATION'
        downgraded = current_tier != 'PROBATION'
        reason = (
            f"Auto-downgraded to PROBATION for period {latest['period_month']} "
            f"(grade {latest_grade}, score={latest['composite_score']}, ppm={latest['defect_ppm']})"
        )
        return {
            'previous_tier': current_tier,
            'new_tier': new_tier,
            'downgraded': downgraded,
            'reason': reason if downgraded else f"Remains on PROBATION ({reason})",
            'capa_recommended': True,
        }

    return {
        'previous_tier': current_tier,
        'new_tier': current_tier,
        'downgraded': False,
        'reason': None,
        'capa_recommended': False,
    }
