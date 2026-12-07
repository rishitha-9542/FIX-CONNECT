"""
FIXCONNECT - Pure Decimal Payroll & Performance Incentives Computation Engine
Evaluates SLA tier bonuses (SILVER >= 90%, GOLD >= 95%, PLATINUM >= 98%),
SLA streak multipliers (>= 10 consecutive passes), First-Time-Fix quality bonuses,
itemized penalty/recovery deductions, and Section 194C (1% / 2%) TDS withholding.
"""

import csv
import io
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

TWO = Decimal('0.01')
ZERO = Decimal('0.00')
HUNDRED = Decimal('100.00')

STREAK_MIN_PASSES = 10
DEFAULT_FTF_BONUS_PER_JOB = Decimal('40.00')
DEFAULT_MIN_FTF_RATE_PCT = Decimal('85.00')
SEC_194C_SINGLE_THRESHOLD = Decimal('30000.00')
SEC_194C_ANNUAL_THRESHOLD = Decimal('100000.00')

BONUS_TYPES = {'SLA_STREAK_BONUS', 'FTF_QUALITY_BONUS'}
DEDUCTION_TYPES = {'PENALTY_LATE_SLA', 'TOOL_DAMAGE_RECOVERY'}

CANONICAL_TIERS = (
    {
        'tier_code': 'SILVER',
        'tier_name': 'Silver SLA Performer',
        'min_sla_pct': Decimal('90.00'),
        'min_jobs_completed': 10,
        'bonus_per_job': Decimal('50.00'),
        'streak_multiplier_pct': Decimal('10.00'),
        'active': True,
    },
    {
        'tier_code': 'GOLD',
        'tier_name': 'Gold SLA Performer',
        'min_sla_pct': Decimal('95.00'),
        'min_jobs_completed': 15,
        'bonus_per_job': Decimal('100.00'),
        'streak_multiplier_pct': Decimal('15.00'),
        'active': True,
    },
    {
        'tier_code': 'PLATINUM',
        'tier_name': 'Platinum SLA Elite',
        'min_sla_pct': Decimal('98.00'),
        'min_jobs_completed': 20,
        'bonus_per_job': Decimal('175.00'),
        'streak_multiplier_pct': Decimal('25.00'),
        'active': True,
    },
)


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO, rounding=ROUND_HALF_UP)


def _field(obj, name: str, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def compute_tier_bonus(
    completed_jobs: int,
    sla_compliance_pct: Decimal,
    tiers: Iterable | None = None,
) -> dict:
    """Selects the highest qualifying active tier and computes per-job tier bonus."""
    jobs = max(0, int(completed_jobs))
    sla = _q(Decimal(str(sla_compliance_pct)))
    tier_pool = list(tiers) if tiers is not None else list(CANONICAL_TIERS)

    qualifying = []
    for tier in tier_pool:
        if not bool(_field(tier, 'active', True)):
            continue
        min_sla = _q(Decimal(str(_field(tier, 'min_sla_pct', '0.00'))))
        min_jobs = int(_field(tier, 'min_jobs_completed', 0))
        if sla >= min_sla and jobs >= min_jobs:
            bonus_per_job = _q(Decimal(str(_field(tier, 'bonus_per_job', '0.00'))))
            streak_pct = _q(Decimal(str(_field(tier, 'streak_multiplier_pct', '0.00'))))
            qualifying.append({
                'tier_code': str(_field(tier, 'tier_code')),
                'tier_name': str(_field(tier, 'tier_name')),
                'min_sla_pct': min_sla,
                'min_jobs_completed': min_jobs,
                'bonus_per_job': bonus_per_job,
                'streak_multiplier_pct': streak_pct,
            })

    if not qualifying:
        return {
            'tier_achieved': 'NONE',
            'tier_name': 'Standard Base',
            'bonus_per_job': ZERO,
            'tier_job_bonus': ZERO,
            'streak_multiplier_pct': ZERO,
        }

    qualifying.sort(
        key=lambda item: (item['min_sla_pct'], item['bonus_per_job'], item['min_jobs_completed']),
        reverse=True,
    )
    best = qualifying[0]
    tier_job_bonus = _q(Decimal(jobs) * best['bonus_per_job'])
    return {
        'tier_achieved': best['tier_code'],
        'tier_name': best['tier_name'],
        'bonus_per_job': best['bonus_per_job'],
        'tier_job_bonus': tier_job_bonus,
        'streak_multiplier_pct': best['streak_multiplier_pct'],
    }


def compute_sla_streak_bonus(
    tier_job_bonus: Decimal,
    consecutive_sla_passes: int,
    streak_multiplier_pct: Decimal,
) -> dict:
    """Awards multiplier bonus on tier job bonus when consecutive SLA passes >= 10."""
    passes = max(0, int(consecutive_sla_passes))
    base = _q(Decimal(str(tier_job_bonus)))
    mult_pct = _q(Decimal(str(streak_multiplier_pct)))

    qualified = passes >= STREAK_MIN_PASSES
    streak_bonus = _q(base * mult_pct / HUNDRED) if (qualified and base > ZERO and mult_pct > ZERO) else ZERO
    return {
        'consecutive_sla_passes': passes,
        'streak_qualified': qualified,
        'streak_multiplier_pct': mult_pct if qualified else ZERO,
        'streak_bonus': streak_bonus,
    }


def compute_ftf_quality_bonus(
    first_time_fix_count: int,
    completed_jobs: int,
    ftf_bonus_per_job: Decimal = DEFAULT_FTF_BONUS_PER_JOB,
    min_ftf_rate_pct: Decimal = DEFAULT_MIN_FTF_RATE_PCT,
) -> dict:
    """Computes First-Time-Fix quality bonus when FTF ratio meets minimum threshold."""
    jobs = max(0, int(completed_jobs))
    ftf_count = max(0, min(int(first_time_fix_count), jobs)) if jobs > 0 else 0
    if jobs == 0 or ftf_count == 0:
        return {
            'first_time_fix_count': ftf_count,
            'ftf_rate_pct': ZERO,
            'ftf_qualified': False,
            'ftf_bonus': ZERO,
        }

    ftf_rate = _q(Decimal(ftf_count) * HUNDRED / Decimal(jobs))
    threshold = _q(Decimal(str(min_ftf_rate_pct)))
    qualified = ftf_rate >= threshold
    bonus = _q(Decimal(ftf_count) * Decimal(str(ftf_bonus_per_job))) if qualified else ZERO
    return {
        'first_time_fix_count': ftf_count,
        'ftf_rate_pct': ftf_rate,
        'ftf_qualified': qualified,
        'ftf_bonus': bonus,
    }


def summarize_adjustments(adjustments: Iterable) -> dict:
    """Groups adjustment ledger entries into itemized bonuses and deductions."""
    by_type = {
        'SLA_STREAK_BONUS': ZERO,
        'FTF_QUALITY_BONUS': ZERO,
        'PENALTY_LATE_SLA': ZERO,
        'TOOL_DAMAGE_RECOVERY': ZERO,
    }
    for adj in adjustments or ():
        etype = str(_field(adj, 'entry_type', '')).upper()
        amt = _q(Decimal(str(_field(adj, 'amount', '0.00'))))
        if etype in by_type:
            by_type[etype] = _q(by_type[etype] + amt)

    adj_bonuses = _q(by_type['SLA_STREAK_BONUS'] + by_type['FTF_QUALITY_BONUS'])
    adj_deductions = _q(by_type['PENALTY_LATE_SLA'] + by_type['TOOL_DAMAGE_RECOVERY'])
    return {
        'by_type': by_type,
        'adjustment_bonuses_total': adj_bonuses,
        'adjustment_deductions_total': adj_deductions,
    }


def compute_tds_194c(
    gross_payout: Decimal,
    entity_type: str = 'INDIVIDUAL',
    pan_verified: bool = True,
    enforce_thresholds: bool = False,
    annual_cumulative_before: Decimal = ZERO,
    single_threshold: Decimal = SEC_194C_SINGLE_THRESHOLD,
    annual_threshold: Decimal = SEC_194C_ANNUAL_THRESHOLD,
) -> dict:
    """
    Computes Section 194C TDS deduction:
      - 1.00% for INDIVIDUAL / HUF with verified PAN
      - 2.00% for FIRM / COMPANY with verified PAN
      - 20.00% penal rate (Section 206AA) when PAN is unverified
    Optionally enforces Section 194C(5) single (Rs 30,000) / annual (Rs 1,00,000) thresholds.
    """
    gross = _q(Decimal(str(gross_payout)))
    norm_entity = str(entity_type or 'INDIVIDUAL').strip().upper()
    if gross <= ZERO:
        return {
            'entity_type': norm_entity,
            'pan_verified': bool(pan_verified),
            'tds_rate_pct': ZERO,
            'tds_section': 'NONE',
            'threshold_triggered': False,
            'tds_deducted': ZERO,
        }

    cum_before = _q(Decimal(str(annual_cumulative_before)))
    threshold_triggered = True
    if enforce_thresholds:
        threshold_triggered = (
            gross >= _q(Decimal(str(single_threshold)))
            or _q(cum_before + gross) >= _q(Decimal(str(annual_threshold)))
        )

    if not threshold_triggered:
        return {
            'entity_type': norm_entity,
            'pan_verified': bool(pan_verified),
            'tds_rate_pct': ZERO,
            'tds_section': '194C_THRESHOLD_EXEMPT',
            'threshold_triggered': False,
            'tds_deducted': ZERO,
        }

    if not pan_verified:
        rate_pct = Decimal('20.00')
        section = '206AA_NO_PAN'
    elif norm_entity in ('INDIVIDUAL', 'HUF'):
        rate_pct = Decimal('1.00')
        section = '194C_1PCT_INDIVIDUAL_HUF'
    else:
        rate_pct = Decimal('2.00')
        section = '194C_2PCT_COMPANY_FIRM'

    tds = _q(gross * rate_pct / HUNDRED)
    return {
        'entity_type': norm_entity,
        'pan_verified': bool(pan_verified),
        'tds_rate_pct': rate_pct,
        'tds_section': section,
        'threshold_triggered': True,
        'tds_deducted': tds,
    }


def calculate_monthly_payout(
    *,
    base_payout: Decimal,
    completed_jobs: int,
    sla_compliance_pct: Decimal,
    consecutive_sla_passes: int = 0,
    first_time_fix_count: int = 0,
    tiers: Iterable | None = None,
    adjustments: Iterable | None = None,
    entity_type: str = 'INDIVIDUAL',
    pan_verified: bool = True,
    enforce_thresholds: bool = False,
    annual_cumulative_before: Decimal = ZERO,
    extra_deductions: Decimal = ZERO,
) -> dict:
    """Computes complete monthly payout slip numbers and itemized breakdown using Decimal math."""
    base = _q(Decimal(str(base_payout)))
    extra_ded = _q(Decimal(str(extra_deductions)))

    tier_res = compute_tier_bonus(completed_jobs, sla_compliance_pct, tiers=tiers)
    streak_res = compute_sla_streak_bonus(
        tier_res['tier_job_bonus'],
        consecutive_sla_passes,
        tier_res['streak_multiplier_pct'],
    )
    ftf_res = compute_ftf_quality_bonus(first_time_fix_count, completed_jobs)
    adj_res = summarize_adjustments(adjustments or ())

    incentive_bonus_total = _q(
        tier_res['tier_job_bonus']
        + streak_res['streak_bonus']
        + ftf_res['ftf_bonus']
        + adj_res['adjustment_bonuses_total']
    )
    deductions_total = _q(extra_ded + adj_res['adjustment_deductions_total'])
    gross_payout = max(ZERO, _q(base + incentive_bonus_total - deductions_total))

    tds_res = compute_tds_194c(
        gross_payout=gross_payout,
        entity_type=entity_type,
        pan_verified=pan_verified,
        enforce_thresholds=enforce_thresholds,
        annual_cumulative_before=annual_cumulative_before,
    )
    tds_deducted = tds_res['tds_deducted']
    net_payable = max(ZERO, _q(gross_payout - tds_deducted))

    return {
        'completed_jobs': max(0, int(completed_jobs)),
        'sla_compliance_pct': _q(Decimal(str(sla_compliance_pct))),
        'base_payout': base,
        'incentive_bonus_total': incentive_bonus_total,
        'deductions_total': deductions_total,
        'gross_payout': gross_payout,
        'tds_194c_deducted': tds_deducted,
        'net_payable': net_payable,
        'tier_achieved': tier_res['tier_achieved'],
        'breakdown': {
            'tier_name': tier_res['tier_name'],
            'bonus_per_job': float(tier_res['bonus_per_job']),
            'tier_job_bonus': float(tier_res['tier_job_bonus']),
            'consecutive_sla_passes': streak_res['consecutive_sla_passes'],
            'streak_qualified': streak_res['streak_qualified'],
            'streak_multiplier_pct': float(streak_res['streak_multiplier_pct']),
            'streak_bonus': float(streak_res['streak_bonus']),
            'first_time_fix_count': ftf_res['first_time_fix_count'],
            'ftf_rate_pct': float(ftf_res['ftf_rate_pct']),
            'ftf_qualified': ftf_res['ftf_qualified'],
            'ftf_bonus': float(ftf_res['ftf_bonus']),
            'adjustment_bonuses_total': float(adj_res['adjustment_bonuses_total']),
            'adjustment_deductions_total': float(adj_res['adjustment_deductions_total']),
            'adjustments_by_type': {k: float(v) for k, v in adj_res['by_type'].items()},
            'tds_section': tds_res['tds_section'],
            'tds_rate_pct': float(tds_res['tds_rate_pct']),
            'entity_type': tds_res['entity_type'],
            'pan_verified': tds_res['pan_verified'],
        },
    }


def _safe_csv_cell(value) -> str:
    text = str(value if value is not None else '')
    if text and text[0] in ('=', '+', '-', '@'):
        return "'" + text
    return text


def export_slips_csv(slips: Iterable) -> str:
    """Exports monthly payout slips as a formula-safe CSV string."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow([
        'slip_number',
        'technician_id',
        'pay_month',
        'completed_jobs',
        'sla_compliance_pct',
        'tier_achieved',
        'base_payout',
        'incentive_bonus_total',
        'deductions_total',
        'gross_payout',
        'tds_194c_deducted',
        'net_payable',
        'status',
        'utr_reference',
    ])
    for slip in slips:
        writer.writerow([
            _safe_csv_cell(_field(slip, 'slip_number')),
            _field(slip, 'technician_id'),
            _safe_csv_cell(_field(slip, 'pay_month')),
            _field(slip, 'completed_jobs'),
            f"{Decimal(str(_field(slip, 'sla_compliance_pct', '0.00'))):.2f}",
            _safe_csv_cell(_field(slip, 'tier_achieved')),
            f"{Decimal(str(_field(slip, 'base_payout', '0.00'))):.2f}",
            f"{Decimal(str(_field(slip, 'incentive_bonus_total', '0.00'))):.2f}",
            f"{Decimal(str(_field(slip, 'deductions_total', '0.00'))):.2f}",
            f"{Decimal(str(_field(slip, 'gross_payout', '0.00'))):.2f}",
            f"{Decimal(str(_field(slip, 'tds_194c_deducted', '0.00'))):.2f}",
            f"{Decimal(str(_field(slip, 'net_payable', '0.00'))):.2f}",
            _safe_csv_cell(_field(slip, 'status')),
            _safe_csv_cell(_field(slip, 'utr_reference', '')),
        ])
    return buf.getvalue()
