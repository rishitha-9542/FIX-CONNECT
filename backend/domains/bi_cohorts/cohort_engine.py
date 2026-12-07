"""
FIXCONNECT - Pure Decimal Business Intelligence Engine
Computes customer cohort LTV/CAC & payback metrics, retention curves,
multi-step category contribution margin waterfalls, technician unit economics,
unit economics health grading (SCALE_READY / HEALTHY / SUBOPTIMAL), and CSV exports.
"""

import csv
import io
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

TWO = Decimal('0.01')
ZERO = Decimal('0.00')
HUNDRED = Decimal('100.00')

SCALE_READY_MIN_RATIO = Decimal('3.00')
HEALTHY_MIN_RATIO = Decimal('1.50')
ZERO_CAC_CAPPED_RATIO = 99.99
UNRECOVERABLE_PAYBACK_MONTHS = 999.0


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO, rounding=ROUND_HALF_UP)


def _dec(val) -> Decimal:
    return Decimal(str(val))


def _field(obj, name: str, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def grade_unit_economics(ltv_cac_ratio: Decimal | float | int) -> str:
    """
    Grades cohort unit economics health based on LTV / CAC ratio:
    - SCALE_READY >= 3.0x
    - HEALTHY >= 1.5x
    - SUBOPTIMAL < 1.5x
    """
    ratio = _q(_dec(ltv_cac_ratio))
    if ratio >= SCALE_READY_MIN_RATIO:
        return 'SCALE_READY'
    if ratio >= HEALTHY_MIN_RATIO:
        return 'HEALTHY'
    return 'SUBOPTIMAL'


def calculate_cohort_metrics(
    initial_customers: int,
    retained_customers: int,
    month_offset: int,
    cumulative_revenue_inr: Decimal,
    acquisition_spend_inr: Decimal,
    gross_margin_pct: Decimal = HUNDRED,
) -> dict:
    """
    Computes Decimal retention rate, LTV per acquired customer, CAC, LTV/CAC ratio,
    and health grade for a cohort snapshot at a given month offset (0..24).
    """
    init_cnt = int(initial_customers)
    ret_cnt = int(retained_customers)
    if init_cnt <= 0:
        raise ValueError("initial_customers must be > 0")
    if ret_cnt < 0 or ret_cnt > init_cnt:
        raise ValueError("retained_customers must be between 0 and initial_customers")
    if int(month_offset) < 0 or int(month_offset) > 24:
        raise ValueError("month_offset must be between 0 and 24")

    cum_rev = _q(_dec(cumulative_revenue_inr))
    acq_spend = _q(_dec(acquisition_spend_inr))
    margin_pct = _q(_dec(gross_margin_pct))

    retention_dec = _q((Decimal(ret_cnt) / Decimal(init_cnt)) * HUNDRED)
    effective_ltv_pool = _q(cum_rev * margin_pct / HUNDRED)
    computed_ltv = _q(effective_ltv_pool / Decimal(init_cnt))
    computed_cac = _q(acq_spend / Decimal(init_cnt))

    if computed_cac > ZERO:
        ratio_dec = _q(computed_ltv / computed_cac)
        ratio_float = float(ratio_dec)
    elif computed_ltv > ZERO:
        ratio_float = ZERO_CAC_CAPPED_RATIO
    else:
        ratio_float = 0.0

    health_grade = grade_unit_economics(ratio_float)
    arpu_retained = _q(cum_rev / Decimal(ret_cnt)) if ret_cnt > 0 else ZERO

    return {
        'retention_rate_pct': float(retention_dec),
        'computed_ltv_inr': computed_ltv,
        'computed_cac_inr': computed_cac,
        'ltv_cac_ratio': ratio_float,
        'health_grade': health_grade,
        'arpu_retained_inr': arpu_retained,
        'cac_payback_achieved': computed_ltv >= computed_cac and computed_ltv > ZERO,
    }


def build_retention_curve(snapshots: Iterable) -> dict:
    """
    Constructs an ordered month-offset retention curve (M0..M24) from cohort snapshots,
    computing period-over-period retention drop, incremental revenue, LTV growth, and
    the exact month offset when cumulative LTV crosses CAC (payback point).
    """
    ordered = sorted(snapshots, key=lambda s: int(_field(s, 'month_offset', 0)))
    if not ordered:
        return {
            'points': [],
            'point_count': 0,
            'latest_offset': None,
            'latest_retention_rate_pct': 0.0,
            'latest_ltv_inr': 0.0,
            'cac_inr': 0.0,
            'latest_ltv_cac_ratio': 0.0,
            'health_grade': 'SUBOPTIMAL',
            'payback_reached': False,
            'payback_offset_month': None,
        }

    points = []
    prev_ret_pct = None
    prev_cum_rev = ZERO
    m0_ltv = None
    payback_offset_month = None

    for snap in ordered:
        offset = int(_field(snap, 'month_offset', 0))
        ret_pct = round(float(_field(snap, 'retention_rate_pct', 0.0)), 2)
        cum_rev = _q(_dec(_field(snap, 'cumulative_revenue_inr', '0.00')))
        ltv = _q(_dec(_field(snap, 'computed_ltv_inr', '0.00')))
        cac = _q(_dec(_field(snap, 'computed_cac_inr', '0.00')))
        ratio = round(float(_field(snap, 'ltv_cac_ratio', 0.0)), 2)

        if m0_ltv is None:
            m0_ltv = ltv

        retention_delta = round(ret_pct - prev_ret_pct, 2) if prev_ret_pct is not None else 0.0
        incremental_rev = _q(cum_rev - prev_cum_rev) if prev_ret_pct is not None else cum_rev
        ltv_expansion_pct = (
            float(_q(((ltv - m0_ltv) / m0_ltv) * HUNDRED))
            if (m0_ltv is not None and m0_ltv > ZERO)
            else 0.0
        )

        paid_back = (ltv >= cac and ltv > ZERO) if cac > ZERO else (ltv > ZERO)
        if paid_back and payback_offset_month is None:
            payback_offset_month = offset

        points.append({
            'snapshot_ref': _field(snap, 'snapshot_ref'),
            'cohort_month': _field(snap, 'cohort_month'),
            'acquisition_channel': _field(snap, 'acquisition_channel'),
            'month_offset': offset,
            'initial_customers': int(_field(snap, 'initial_customers', 0)),
            'retained_customers': int(_field(snap, 'retained_customers', 0)),
            'retention_rate_pct': ret_pct,
            'retention_delta_pct': retention_delta,
            'cumulative_revenue_inr': float(cum_rev),
            'incremental_revenue_inr': float(incremental_rev),
            'computed_ltv_inr': float(ltv),
            'computed_cac_inr': float(cac),
            'ltv_cac_ratio': ratio,
            'ltv_expansion_pct': ltv_expansion_pct,
            'cac_payback_achieved': paid_back,
            'health_grade': grade_unit_economics(ratio),
        })
        prev_ret_pct = ret_pct
        prev_cum_rev = cum_rev

    latest = points[-1]
    return {
        'points': points,
        'point_count': len(points),
        'latest_offset': latest['month_offset'],
        'latest_retention_rate_pct': latest['retention_rate_pct'],
        'latest_ltv_inr': latest['computed_ltv_inr'],
        'cac_inr': latest['computed_cac_inr'],
        'latest_ltv_cac_ratio': latest['ltv_cac_ratio'],
        'health_grade': latest['health_grade'],
        'payback_reached': payback_offset_month is not None,
        'payback_offset_month': payback_offset_month,
    }


def compute_margin_waterfall(
    gross_billed_inr: Decimal,
    discounts_refunds_inr: Decimal = ZERO,
    parts_cogs_inr: Decimal = ZERO,
    tech_payout_inr: Decimal = ZERO,
    warranty_reserve_inr: Decimal = ZERO,
    gateway_fees_inr: Decimal = ZERO,
) -> dict:
    """
    Computes the multi-step category contribution margin waterfall:
    Gross Billed -> (- Discounts/Refunds) -> Net Revenue -> (- Parts COGS)
    -> (- Tech Payout) -> (- Warranty Reserve) -> (- Gateway Fees) -> Contribution Margin & %.
    """
    gross = _q(_dec(gross_billed_inr))
    discounts = _q(_dec(discounts_refunds_inr))
    cogs = _q(_dec(parts_cogs_inr))
    payout = _q(_dec(tech_payout_inr))
    warranty = _q(_dec(warranty_reserve_inr))
    gateway = _q(_dec(gateway_fees_inr))

    net_revenue = _q(gross - discounts)
    after_cogs = _q(net_revenue - cogs)
    after_tech_payout = _q(after_cogs - payout)
    after_warranty = _q(after_tech_payout - warranty)
    contribution_margin = _q(after_warranty - gateway)

    if net_revenue > ZERO:
        margin_pct_dec = _q((contribution_margin / net_revenue) * HUNDRED)
        margin_pct = float(margin_pct_dec)
    else:
        margin_pct = 0.0

    def _pct_of_net(amount: Decimal) -> float:
        if net_revenue <= ZERO:
            return 0.0
        return float(_q((amount / net_revenue) * HUNDRED))

    steps = [
        {'step': 'GROSS_BILLED', 'label': 'Gross Billed Revenue', 'amount_inr': float(gross), 'running_balance_inr': float(gross), 'pct_of_net': _pct_of_net(gross)},
        {'step': 'DISCOUNTS_REFUNDS', 'label': 'Discounts & Refunds', 'amount_inr': float(-discounts), 'running_balance_inr': float(net_revenue), 'pct_of_net': _pct_of_net(discounts)},
        {'step': 'NET_REVENUE', 'label': 'Net Revenue', 'amount_inr': float(net_revenue), 'running_balance_inr': float(net_revenue), 'pct_of_net': 100.0 if net_revenue > ZERO else 0.0},
        {'step': 'PARTS_COGS', 'label': 'Spare Parts COGS', 'amount_inr': float(-cogs), 'running_balance_inr': float(after_cogs), 'pct_of_net': _pct_of_net(cogs)},
        {'step': 'TECH_PAYOUT', 'label': 'Technician Payout', 'amount_inr': float(-payout), 'running_balance_inr': float(after_tech_payout), 'pct_of_net': _pct_of_net(payout)},
        {'step': 'WARRANTY_RESERVE', 'label': '30-Day Warranty Reserve', 'amount_inr': float(-warranty), 'running_balance_inr': float(after_warranty), 'pct_of_net': _pct_of_net(warranty)},
        {'step': 'GATEWAY_FEES', 'label': 'Payment Gateway Fees', 'amount_inr': float(-gateway), 'running_balance_inr': float(contribution_margin), 'pct_of_net': _pct_of_net(gateway)},
        {'step': 'CONTRIBUTION_MARGIN', 'label': 'Contribution Margin', 'amount_inr': float(contribution_margin), 'running_balance_inr': float(contribution_margin), 'pct_of_net': margin_pct},
    ]

    return {
        'gross_billed_inr': gross,
        'discounts_refunds_inr': discounts,
        'net_revenue_inr': net_revenue,
        'parts_cogs_inr': cogs,
        'tech_payout_inr': payout,
        'warranty_reserve_inr': warranty,
        'gateway_fees_inr': gateway,
        'gross_profit_after_cogs_inr': after_cogs,
        'contribution_margin_inr': contribution_margin,
        'contribution_margin_pct': margin_pct,
        'steps': steps,
    }


def calculate_technician_unit_economics(
    jobs_completed: int,
    gross_revenue_inr: Decimal,
    incentive_payout_inr: Decimal,
    rework_cost_inr: Decimal,
    onboarding_cac_inr: Decimal,
) -> dict:
    """
    Computes technician monthly net margin, net margin per job, and onboarding CAC payback period (months).
    """
    jobs = int(jobs_completed)
    if jobs <= 0:
        raise ValueError("jobs_completed must be > 0")

    gross = _q(_dec(gross_revenue_inr))
    payout = _q(_dec(incentive_payout_inr))
    rework = _q(_dec(rework_cost_inr))
    cac = _q(_dec(onboarding_cac_inr))

    monthly_net_margin = _q(gross - payout - rework)
    net_margin_per_job = _q(monthly_net_margin / Decimal(jobs))
    gross_revenue_per_job = _q(gross / Decimal(jobs))

    if cac == ZERO:
        payback_months = 0.0
        payback_status = 'ZERO_CAC'
    elif monthly_net_margin <= ZERO:
        payback_months = UNRECOVERABLE_PAYBACK_MONTHS
        payback_status = 'UNRECOVERABLE'
    else:
        payback_dec = _q(cac / monthly_net_margin)
        payback_months = float(payback_dec)
        if payback_months <= 2.0:
            payback_status = 'FAST_PAYBACK'
        elif payback_months <= 6.0:
            payback_status = 'MODERATE_PAYBACK'
        else:
            payback_status = 'SLOW_PAYBACK'

    rework_pct = float(_q((rework / gross) * HUNDRED)) if gross > ZERO else 0.0

    return {
        'jobs_completed': jobs,
        'monthly_net_margin_inr': monthly_net_margin,
        'net_margin_per_job_inr': net_margin_per_job,
        'gross_revenue_per_job_inr': gross_revenue_per_job,
        'onboarding_cac_inr': cac,
        'payback_months': payback_months,
        'payback_status': payback_status,
        'rework_cost_pct_of_revenue': rework_pct,
    }


def export_cohorts_csv(snapshots: Iterable) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        'snapshot_ref',
        'cohort_month',
        'acquisition_channel',
        'month_offset',
        'initial_customers',
        'retained_customers',
        'retention_rate_pct',
        'cumulative_revenue_inr',
        'acquisition_spend_inr',
        'computed_ltv_inr',
        'computed_cac_inr',
        'ltv_cac_ratio',
        'health_grade',
    ])
    for row in snapshots:
        ratio = round(float(_field(row, 'ltv_cac_ratio', 0.0)), 2)
        writer.writerow([
            _field(row, 'snapshot_ref', ''),
            _field(row, 'cohort_month', ''),
            _field(row, 'acquisition_channel', ''),
            _field(row, 'month_offset', 0),
            _field(row, 'initial_customers', 0),
            _field(row, 'retained_customers', 0),
            f"{float(_field(row, 'retention_rate_pct', 0.0)):.2f}",
            f"{float(_field(row, 'cumulative_revenue_inr', 0.0)):.2f}",
            f"{float(_field(row, 'acquisition_spend_inr', 0.0)):.2f}",
            f"{float(_field(row, 'computed_ltv_inr', 0.0)):.2f}",
            f"{float(_field(row, 'computed_cac_inr', 0.0)):.2f}",
            f"{ratio:.2f}",
            grade_unit_economics(ratio),
        ])
    return buf.getvalue()


def export_waterfalls_csv(waterfalls: Iterable) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        'waterfall_ref',
        'period_month',
        'appliance_category',
        'gross_billed_inr',
        'discounts_refunds_inr',
        'net_revenue_inr',
        'parts_cogs_inr',
        'tech_payout_inr',
        'warranty_reserve_inr',
        'gateway_fees_inr',
        'contribution_margin_inr',
        'contribution_margin_pct',
    ])
    for row in waterfalls:
        writer.writerow([
            _field(row, 'waterfall_ref', ''),
            _field(row, 'period_month', ''),
            _field(row, 'appliance_category', ''),
            f"{float(_field(row, 'gross_billed_inr', 0.0)):.2f}",
            f"{float(_field(row, 'discounts_refunds_inr', 0.0)):.2f}",
            f"{float(_field(row, 'net_revenue_inr', 0.0)):.2f}",
            f"{float(_field(row, 'parts_cogs_inr', 0.0)):.2f}",
            f"{float(_field(row, 'tech_payout_inr', 0.0)):.2f}",
            f"{float(_field(row, 'warranty_reserve_inr', 0.0)):.2f}",
            f"{float(_field(row, 'gateway_fees_inr', 0.0)):.2f}",
            f"{float(_field(row, 'contribution_margin_inr', 0.0)):.2f}",
            f"{float(_field(row, 'contribution_margin_pct', 0.0)):.2f}",
        ])
    return buf.getvalue()
