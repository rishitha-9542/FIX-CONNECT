"""
Unit tests for BI Cohorts Engine (Decimal LTV/CAC, retention curve, margin waterfall,
technician unit economics payback, health grading, CSV exports) & Validators.
"""

from decimal import Decimal
import pytest

from backend.domains.bi_cohorts import cohort_engine
from backend.domains.bi_cohorts.validators import (
    BiValidationError,
    validate_cohort_snapshot_payload,
    validate_tech_econ_payload,
    validate_waterfall_payload,
)


def test_unit_economics_health_grading_boundaries():
    assert cohort_engine.grade_unit_economics(Decimal('3.00')) == 'SCALE_READY'
    assert cohort_engine.grade_unit_economics(4.25) == 'SCALE_READY'
    assert cohort_engine.grade_unit_economics(Decimal('2.99')) == 'HEALTHY'
    assert cohort_engine.grade_unit_economics(1.50) == 'HEALTHY'
    assert cohort_engine.grade_unit_economics(1.49) == 'SUBOPTIMAL'
    assert cohort_engine.grade_unit_economics(0.0) == 'SUBOPTIMAL'


def test_calculate_cohort_metrics_decimal_precision_and_zero_cac():
    # 100 initial, 65 retained -> 65.00% retention
    # 360000 revenue / 100 = 3600.00 LTV; 90000 spend / 100 = 900.00 CAC -> 4.00x (SCALE_READY)
    res = cohort_engine.calculate_cohort_metrics(
        initial_customers=100,
        retained_customers=65,
        month_offset=6,
        cumulative_revenue_inr=Decimal('360000.00'),
        acquisition_spend_inr=Decimal('90000.00'),
    )
    assert res['retention_rate_pct'] == 65.0
    assert res['computed_ltv_inr'] == Decimal('3600.00')
    assert res['computed_cac_inr'] == Decimal('900.00')
    assert res['ltv_cac_ratio'] == 4.0
    assert res['health_grade'] == 'SCALE_READY'
    assert res['cac_payback_achieved'] is True

    # Zero acquisition spend (organic) with positive revenue caps ratio cleanly as SCALE_READY
    org = cohort_engine.calculate_cohort_metrics(
        initial_customers=50,
        retained_customers=40,
        month_offset=1,
        cumulative_revenue_inr=Decimal('50000.00'),
        acquisition_spend_inr=Decimal('0.00'),
    )
    assert org['computed_cac_inr'] == Decimal('0.00')
    assert org['ltv_cac_ratio'] == cohort_engine.ZERO_CAC_CAPPED_RATIO
    assert org['health_grade'] == 'SCALE_READY'

    with pytest.raises(ValueError):
        cohort_engine.calculate_cohort_metrics(
            initial_customers=10,
            retained_customers=11,
            month_offset=1,
            cumulative_revenue_inr=Decimal('1000.00'),
            acquisition_spend_inr=Decimal('500.00'),
        )


def test_build_retention_curve_orders_offsets_and_detects_payback_month():
    # Supply out-of-order snapshots across M0, M1, M3, M6
    snaps = [
        {
            'snapshot_ref': 'S-M6',
            'cohort_month': '2026-01',
            'acquisition_channel': 'PAID_ADS',
            'initial_customers': 100,
            'month_offset': 6,
            'retained_customers': 45,
            'retention_rate_pct': 45.0,
            'cumulative_revenue_inr': Decimal('320000.00'),
            'computed_ltv_inr': Decimal('3200.00'),
            'computed_cac_inr': Decimal('1000.00'),
            'ltv_cac_ratio': 3.2,
        },
        {
            'snapshot_ref': 'S-M0',
            'cohort_month': '2026-01',
            'acquisition_channel': 'PAID_ADS',
            'initial_customers': 100,
            'month_offset': 0,
            'retained_customers': 100,
            'retention_rate_pct': 100.0,
            'cumulative_revenue_inr': Decimal('60000.00'),
            'computed_ltv_inr': Decimal('600.00'),
            'computed_cac_inr': Decimal('1000.00'),
            'ltv_cac_ratio': 0.6,
        },
        {
            'snapshot_ref': 'S-M3',
            'cohort_month': '2026-01',
            'acquisition_channel': 'PAID_ADS',
            'initial_customers': 100,
            'month_offset': 3,
            'retained_customers': 60,
            'retention_rate_pct': 60.0,
            'cumulative_revenue_inr': Decimal('180000.00'),
            'computed_ltv_inr': Decimal('1800.00'),
            'computed_cac_inr': Decimal('1000.00'),
            'ltv_cac_ratio': 1.8,
        },
        {
            'snapshot_ref': 'S-M1',
            'cohort_month': '2026-01',
            'acquisition_channel': 'PAID_ADS',
            'initial_customers': 100,
            'month_offset': 1,
            'retained_customers': 80,
            'retention_rate_pct': 80.0,
            'cumulative_revenue_inr': Decimal('95000.00'),
            'computed_ltv_inr': Decimal('950.00'),
            'computed_cac_inr': Decimal('1000.00'),
            'ltv_cac_ratio': 0.95,
        },
    ]

    curve = cohort_engine.build_retention_curve(snaps)
    assert curve['point_count'] == 4
    assert [p['month_offset'] for p in curve['points']] == [0, 1, 3, 6]
    assert curve['payback_reached'] is True
    assert curve['payback_offset_month'] == 3
    assert curve['health_grade'] == 'SCALE_READY'
    assert curve['points'][1]['retention_delta_pct'] == -20.0
    assert curve['points'][2]['incremental_revenue_inr'] == 85000.0

    empty = cohort_engine.build_retention_curve([])
    assert empty['point_count'] == 0
    assert empty['payback_reached'] is False


def test_compute_margin_waterfall_exact_multi_step_math():
    wf = cohort_engine.compute_margin_waterfall(
        gross_billed_inr=Decimal('500000.00'),
        discounts_refunds_inr=Decimal('25000.00'),
        parts_cogs_inr=Decimal('135000.00'),
        tech_payout_inr=Decimal('160000.00'),
        warranty_reserve_inr=Decimal('19000.00'),
        gateway_fees_inr=Decimal('9500.00'),
    )
    # Net = 475,000; after COGS = 340,000; after payout = 180,000;
    # after warranty = 161,000; after gateway = 151,500; pct = 151500/475000 = 31.89%
    assert wf['net_revenue_inr'] == Decimal('475000.00')
    assert wf['gross_profit_after_cogs_inr'] == Decimal('340000.00')
    assert wf['contribution_margin_inr'] == Decimal('151500.00')
    assert wf['contribution_margin_pct'] == 31.89
    assert len(wf['steps']) == 8
    assert wf['steps'][-1]['step'] == 'CONTRIBUTION_MARGIN'
    assert wf['steps'][-1]['running_balance_inr'] == 151500.0

    # Negative contribution margin scenario
    loss_wf = cohort_engine.compute_margin_waterfall(
        gross_billed_inr=Decimal('10000.00'),
        discounts_refunds_inr=Decimal('2000.00'),
        parts_cogs_inr=Decimal('5000.00'),
        tech_payout_inr=Decimal('4500.00'),
    )
    assert loss_wf['net_revenue_inr'] == Decimal('8000.00')
    assert loss_wf['contribution_margin_inr'] == Decimal('-1500.00')
    assert loss_wf['contribution_margin_pct'] == -18.75


def test_calculate_technician_unit_economics_and_payback_tiers():
    # Monthly net margin = 80000 - 32000 - 2000 = 46000; per job = 1150.00; payback = 18000 / 46000 = 0.39 mo
    fast = cohort_engine.calculate_technician_unit_economics(
        jobs_completed=40,
        gross_revenue_inr=Decimal('80000.00'),
        incentive_payout_inr=Decimal('32000.00'),
        rework_cost_inr=Decimal('2000.00'),
        onboarding_cac_inr=Decimal('18000.00'),
    )
    assert fast['monthly_net_margin_inr'] == Decimal('46000.00')
    assert fast['net_margin_per_job_inr'] == Decimal('1150.00')
    assert fast['payback_months'] == 0.39
    assert fast['payback_status'] == 'FAST_PAYBACK'

    unrecoverable = cohort_engine.calculate_technician_unit_economics(
        jobs_completed=10,
        gross_revenue_inr=Decimal('15000.00'),
        incentive_payout_inr=Decimal('12000.00'),
        rework_cost_inr=Decimal('4000.00'),
        onboarding_cac_inr=Decimal('9000.00'),
    )
    assert unrecoverable['monthly_net_margin_inr'] == Decimal('-1000.00')
    assert unrecoverable['net_margin_per_job_inr'] == Decimal('-100.00')
    assert unrecoverable['payback_months'] == cohort_engine.UNRECOVERABLE_PAYBACK_MONTHS
    assert unrecoverable['payback_status'] == 'UNRECOVERABLE'


def test_validators_reject_invalid_payloads():
    with pytest.raises(BiValidationError):
        validate_cohort_snapshot_payload({
            'cohort_month': '2026-13',
            'acquisition_channel': 'PAID_ADS',
            'initial_customers': 10,
            'month_offset': 0,
            'cumulative_revenue_inr': 1000,
        })

    with pytest.raises(BiValidationError):
        validate_cohort_snapshot_payload({
            'cohort_month': '2026-04',
            'acquisition_channel': 'PAID_ADS',
            'initial_customers': 20,
            'month_offset': 25,
            'retained_customers': 10,
            'cumulative_revenue_inr': 1000,
        })

    with pytest.raises(BiValidationError):
        validate_cohort_snapshot_payload({
            'cohort_month': '2026-04',
            'acquisition_channel': 'PAID_ADS',
            'initial_customers': 20,
            'month_offset': 2,
            'retained_customers': 25,
            'cumulative_revenue_inr': 1000,
        })

    with pytest.raises(BiValidationError):
        validate_waterfall_payload({
            'period_month': '2026-04',
            'appliance_category': 'AC',
            'gross_billed_inr': 10000,
            'discounts_refunds_inr': 12000,
        })

    with pytest.raises(BiValidationError):
        validate_tech_econ_payload({
            'technician_id': True,
            'period_month': '2026-04',
            'jobs_completed': 10,
            'gross_revenue_inr': 10000,
        })


def test_csv_exports_include_headers_and_rows():
    cohort_csv = cohort_engine.export_cohorts_csv([{
        'snapshot_ref': 'COH-202604-PAID-M03',
        'cohort_month': '2026-04',
        'acquisition_channel': 'PAID_ADS',
        'month_offset': 3,
        'initial_customers': 100,
        'retained_customers': 60,
        'retention_rate_pct': 60.0,
        'cumulative_revenue_inr': 240000.0,
        'acquisition_spend_inr': 60000.0,
        'computed_ltv_inr': 2400.0,
        'computed_cac_inr': 600.0,
        'ltv_cac_ratio': 4.0,
    }])
    assert 'snapshot_ref,cohort_month,acquisition_channel' in cohort_csv
    assert 'COH-202604-PAID-M03,2026-04,PAID_ADS,3,100,60,60.00' in cohort_csv
    assert 'SCALE_READY' in cohort_csv

    wf_csv = cohort_engine.export_waterfalls_csv([{
        'waterfall_ref': 'WF-202604-AC',
        'period_month': '2026-04',
        'appliance_category': 'AC',
        'gross_billed_inr': 100000.0,
        'discounts_refunds_inr': 5000.0,
        'net_revenue_inr': 95000.0,
        'parts_cogs_inr': 25000.0,
        'tech_payout_inr': 30000.0,
        'warranty_reserve_inr': 3000.0,
        'gateway_fees_inr': 2000.0,
        'contribution_margin_inr': 35000.0,
        'contribution_margin_pct': 36.84,
    }])
    assert 'waterfall_ref,period_month,appliance_category' in wf_csv
    assert 'WF-202604-AC,2026-04,AC' in wf_csv
