"""
Unit tests for pure Decimal payroll computation engine and domain validators.
"""

from decimal import Decimal
import pytest

from backend.domains.incentives_payroll.payroll_engine import (
    calculate_monthly_payout,
    compute_ftf_quality_bonus,
    compute_sla_streak_bonus,
    compute_tds_194c,
    compute_tier_bonus,
    export_slips_csv,
    summarize_adjustments,
)
from backend.domains.incentives_payroll.validators import (
    PayrollStateError,
    PayrollValidationError,
    parse_decimal,
    validate_pay_month,
    validate_slip_transition,
    validate_utr,
)


def test_tier_qualification_boundaries_and_inactive_tiers():
    # Below 90% -> NONE
    none_res = compute_tier_bonus(completed_jobs=25, sla_compliance_pct=Decimal('89.99'))
    assert none_res['tier_achieved'] == 'NONE'
    assert none_res['tier_job_bonus'] == Decimal('0.00')

    # Exactly 90% with >= 10 jobs -> SILVER (12 * 50 = 600)
    silver_res = compute_tier_bonus(completed_jobs=12, sla_compliance_pct=Decimal('90.00'))
    assert silver_res['tier_achieved'] == 'SILVER'
    assert silver_res['tier_job_bonus'] == Decimal('600.00')

    # 95% with 16 jobs -> GOLD (16 * 100 = 1600)
    gold_res = compute_tier_bonus(completed_jobs=16, sla_compliance_pct=Decimal('95.00'))
    assert gold_res['tier_achieved'] == 'GOLD'
    assert gold_res['tier_job_bonus'] == Decimal('1600.00')

    # 98.5% with only 18 jobs (<20 for PLATINUM) falls back to GOLD
    fallback_res = compute_tier_bonus(completed_jobs=18, sla_compliance_pct=Decimal('98.50'))
    assert fallback_res['tier_achieved'] == 'GOLD'

    # 98.0% with 20 jobs -> PLATINUM (20 * 175 = 3500)
    plat_res = compute_tier_bonus(completed_jobs=20, sla_compliance_pct=Decimal('98.00'))
    assert plat_res['tier_achieved'] == 'PLATINUM'
    assert plat_res['tier_job_bonus'] == Decimal('3500.00')

    # Custom inactive tier must be ignored
    custom_tiers = [
        {
            'tier_code': 'DIAMOND',
            'tier_name': 'Disabled Diamond',
            'min_sla_pct': Decimal('99.00'),
            'min_jobs_completed': 10,
            'bonus_per_job': Decimal('500.00'),
            'streak_multiplier_pct': Decimal('50.00'),
            'active': False,
        },
        {
            'tier_code': 'SILVER',
            'tier_name': 'Silver',
            'min_sla_pct': Decimal('90.00'),
            'min_jobs_completed': 10,
            'bonus_per_job': Decimal('50.00'),
            'streak_multiplier_pct': Decimal('10.00'),
            'active': True,
        },
    ]
    active_res = compute_tier_bonus(completed_jobs=15, sla_compliance_pct=Decimal('99.50'), tiers=custom_tiers)
    assert active_res['tier_achieved'] == 'SILVER'


def test_sla_streak_multiplier_and_ftf_quality_bonus():
    # 9 consecutive passes -> no streak bonus
    no_streak = compute_sla_streak_bonus(Decimal('1600.00'), consecutive_sla_passes=9, streak_multiplier_pct=Decimal('15.00'))
    assert no_streak['streak_qualified'] is False
    assert no_streak['streak_bonus'] == Decimal('0.00')

    # 10 consecutive passes -> 15% of 1600 = 240.00
    with_streak = compute_sla_streak_bonus(Decimal('1600.00'), consecutive_sla_passes=10, streak_multiplier_pct=Decimal('15.00'))
    assert with_streak['streak_qualified'] is True
    assert with_streak['streak_bonus'] == Decimal('240.00')

    # FTF < 85% -> 0.00
    low_ftf = compute_ftf_quality_bonus(first_time_fix_count=16, completed_jobs=20)
    assert low_ftf['ftf_rate_pct'] == Decimal('80.00')
    assert low_ftf['ftf_qualified'] is False
    assert low_ftf['ftf_bonus'] == Decimal('0.00')

    # FTF = 90% (18/20) -> 18 * 40 = 720.00
    high_ftf = compute_ftf_quality_bonus(first_time_fix_count=18, completed_jobs=20)
    assert high_ftf['ftf_rate_pct'] == Decimal('90.00')
    assert high_ftf['ftf_qualified'] is True
    assert high_ftf['ftf_bonus'] == Decimal('720.00')


def test_section_194c_tds_and_threshold_rules():
    # Individual / HUF -> 1%
    ind = compute_tds_194c(Decimal('25000.00'), entity_type='INDIVIDUAL', pan_verified=True)
    assert ind['tds_rate_pct'] == Decimal('1.00')
    assert ind['tds_deducted'] == Decimal('250.00')

    # Company / Firm -> 2%
    comp = compute_tds_194c(Decimal('25000.00'), entity_type='COMPANY', pan_verified=True)
    assert comp['tds_rate_pct'] == Decimal('2.00')
    assert comp['tds_deducted'] == Decimal('500.00')

    # Unverified PAN -> 20% Section 206AA
    no_pan = compute_tds_194c(Decimal('10000.00'), entity_type='INDIVIDUAL', pan_verified=False)
    assert no_pan['tds_rate_pct'] == Decimal('20.00')
    assert no_pan['tds_deducted'] == Decimal('2000.00')

    # Threshold enforcement: Rs 25k single + Rs 40k cumulative (< 1L) -> exempt
    exempt = compute_tds_194c(
        Decimal('25000.00'),
        entity_type='INDIVIDUAL',
        enforce_thresholds=True,
        annual_cumulative_before=Decimal('40000.00'),
    )
    assert exempt['threshold_triggered'] is False
    assert exempt['tds_deducted'] == Decimal('0.00')

    # Threshold triggered when crossing Rs 1,00,000 cumulative
    triggered = compute_tds_194c(
        Decimal('25000.00'),
        entity_type='INDIVIDUAL',
        enforce_thresholds=True,
        annual_cumulative_before=Decimal('80000.00'),
    )
    assert triggered['threshold_triggered'] is True
    assert triggered['tds_deducted'] == Decimal('250.00')


def test_full_monthly_payout_computation_with_adjustments_and_clamping():
    adjustments = [
        {'entry_type': 'SLA_STREAK_BONUS', 'amount': '300.00'},
        {'entry_type': 'FTF_QUALITY_BONUS', 'amount': '200.00'},
        {'entry_type': 'PENALTY_LATE_SLA', 'amount': '450.00'},
        {'entry_type': 'TOOL_DAMAGE_RECOVERY', 'amount': '550.00'},
    ]
    adj_sum = summarize_adjustments(adjustments)
    assert adj_sum['adjustment_bonuses_total'] == Decimal('500.00')
    assert adj_sum['adjustment_deductions_total'] == Decimal('1000.00')

    # PLATINUM: 20 jobs * 175 = 3500; streak 12 passes -> 25% * 3500 = 875;
    # FTF 18/20 (90%) -> 18 * 40 = 720; manual bonus = 500 -> total bonus = 5595.00
    # Deductions = 1000.00; base = 20405.00 -> gross = 20405 + 5595 - 1000 = 25000.00
    # Company TDS 2% = 500.00 -> net = 24500.00
    result = calculate_monthly_payout(
        base_payout=Decimal('20405.00'),
        completed_jobs=20,
        sla_compliance_pct=Decimal('98.50'),
        consecutive_sla_passes=12,
        first_time_fix_count=18,
        adjustments=adjustments,
        entity_type='COMPANY',
    )
    assert result['tier_achieved'] == 'PLATINUM'
    assert result['incentive_bonus_total'] == Decimal('5595.00')
    assert result['deductions_total'] == Decimal('1000.00')
    assert result['gross_payout'] == Decimal('25000.00')
    assert result['tds_194c_deducted'] == Decimal('500.00')
    assert result['net_payable'] == Decimal('24500.00')

    # Deductions larger than earnings clamp gross & net cleanly to 0.00
    clamped = calculate_monthly_payout(
        base_payout=Decimal('500.00'),
        completed_jobs=2,
        sla_compliance_pct=Decimal('75.00'),
        adjustments=[{'entry_type': 'TOOL_DAMAGE_RECOVERY', 'amount': '2000.00'}],
    )
    assert clamped['gross_payout'] == Decimal('0.00')
    assert clamped['tds_194c_deducted'] == Decimal('0.00')
    assert clamped['net_payable'] == Decimal('0.00')


def test_slip_state_machine_validators_and_csv_sanitization():
    assert validate_slip_transition('DRAFT', 'APPROVED') == 'APPROVED'
    assert validate_slip_transition('APPROVED', 'PAID') == 'PAID'
    assert validate_slip_transition('DRAFT', 'VOIDED') == 'VOIDED'
    assert validate_slip_transition('APPROVED', 'VOIDED') == 'VOIDED'

    with pytest.raises(PayrollStateError):
        validate_slip_transition('DRAFT', 'PAID')
    with pytest.raises(PayrollStateError):
        validate_slip_transition('PAID', 'VOIDED')
    with pytest.raises(PayrollStateError):
        validate_slip_transition('VOIDED', 'APPROVED')

    assert validate_pay_month('2026-12') == '2026-12'
    with pytest.raises(PayrollValidationError):
        validate_pay_month('2026-13')

    assert parse_decimal('123.456', 'amount') == Decimal('123.46')
    with pytest.raises(PayrollValidationError):
        parse_decimal('NaN', 'amount')
    with pytest.raises(PayrollValidationError):
        validate_utr('123')

    csv_out = export_slips_csv([
        {
            'slip_number': '=CMD()',
            'technician_id': 4,
            'pay_month': '2026-12',
            'completed_jobs': 20,
            'sla_compliance_pct': Decimal('98.00'),
            'tier_achieved': 'PLATINUM',
            'base_payout': Decimal('20000.00'),
            'incentive_bonus_total': Decimal('3500.00'),
            'deductions_total': Decimal('0.00'),
            'gross_payout': Decimal('23500.00'),
            'tds_194c_deducted': Decimal('235.00'),
            'net_payable': Decimal('23265.00'),
            'status': 'PAID',
            'utr_reference': '+UTR999111',
        }
    ])
    assert "'=CMD()" in csv_out
    assert "'+UTR999111" in csv_out
