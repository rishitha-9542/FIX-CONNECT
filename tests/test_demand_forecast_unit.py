"""
Unit tests for Demand Forecasting Engine, Wilson EOQ, ABC-XYZ Matrix & Validators.
"""

from decimal import Decimal
import math
import pytest

from backend.domains.demand_forecasting import forecast_engine
from backend.domains.demand_forecasting.validators import (
    DemandForecastError,
    validate_forecast_request,
    validate_profile_payload,
    validate_proposal_decision,
    validate_stock_adjustment,
)
from backend.services.parts_procurement_service import parts_procurement_service


def test_engine_reuses_parts_procurement_service_without_duplicating_tables():
    # Ensure forecast_engine does not duplicate Z-score or seasonal factor tables
    assert not hasattr(forecast_engine, 'SEASONAL_FACTORS')
    assert not hasattr(forecast_engine, 'SERVICE_LEVEL_Z')

    direct = parts_procurement_service.calculate_safety_stock_and_reorder_point(
        average_daily_demand=6.0,
        demand_std_dev=2.0,
        lead_time_days=8.0,
        lead_time_std_dev=1.5,
        service_level=0.99,
    )
    via_engine = forecast_engine.compute_safety_stock_and_rop(
        avg_daily_demand=6.0,
        demand_std_dev=2.0,
        lead_time_days=8.0,
        lead_time_std_dev=1.5,
        service_level=0.99,
    )
    assert via_engine == direct
    assert via_engine['z_score_multiplier'] == 2.326


def test_wilson_eoq_formula_exact_calculation():
    # D = 4 * 365 = 1460; S = 500; H = 1000 * 0.20 = 200
    # EOQ = ceil(sqrt(2 * 1460 * 500 / 200)) = ceil(sqrt(7300)) = ceil(85.44) = 86
    eoq = forecast_engine.compute_wilson_eoq(
        avg_daily_demand=4.0,
        ordering_cost=Decimal('500.00'),
        unit_cost=Decimal('1000.00'),
        holding_rate_pct=Decimal('20.00'),
    )
    expected = math.ceil(math.sqrt((2.0 * (4.0 * 365.0) * 500.0) / 200.0))
    assert eoq == expected == 86

    with pytest.raises(DemandForecastError):
        forecast_engine.compute_wilson_eoq(
            avg_daily_demand=0.0,
            ordering_cost=Decimal('500.00'),
            unit_cost=Decimal('1000.00'),
            holding_rate_pct=Decimal('20.00'),
        )


def test_abc_portfolio_pareto_and_xyz_classification():
    # Portfolio: 850k (A), 100k (B: prior share 85% < 95%), 50k (C: prior share 95%)
    pareto = forecast_engine.classify_abc_portfolio([
        (1, Decimal('50000.00')),
        (2, Decimal('850000.00')),
        (3, Decimal('100000.00')),
    ])
    assert pareto == {2: 'A', 3: 'B', 1: 'C'}
    assert forecast_engine.classify_abc_portfolio([]) == {}

    xyz_x, cv_x = forecast_engine.classify_xyz(10.0, 2.0)  # CV 0.20 <= 0.25
    xyz_y, cv_y = forecast_engine.classify_xyz(10.0, 4.0)  # CV 0.40 <= 0.50
    xyz_z, cv_z = forecast_engine.classify_xyz(10.0, 7.0)  # CV 0.70 > 0.50
    assert (xyz_x, cv_x) == ('X', 0.2)
    assert (xyz_y, cv_y) == ('Y', 0.4)
    assert (xyz_z, cv_z) == ('Z', 0.7)

    policy_ax = forecast_engine.get_abc_xyz_policy('A', 'X')
    assert policy_ax['recommended_service_level'] == 0.99
    assert policy_ax['review_cadence'] == 'DAILY'


def test_seasonal_forecast_curve_and_cover_days():
    curve = forecast_engine.compute_seasonal_forecast(
        seasonal_category='AC_COOLING_COMPONENTS',
        avg_daily_demand=5.0,
        safety_stock_units=15,
        lead_time_days=6.0,
        horizon_months=12,
    )
    assert len(curve) == 12
    may = next(m for m in curve if m['forecast_month_num'] == 5)
    assert may['seasonal_index'] == 2.1
    assert may['demand_intensity'] == 'PEAK_SURGE'
    assert may['projected_monthly_units'] == math.ceil(150.0 * 2.1)
    assert may['recommended_stock_cover_days'] > 6.0


def test_replenishment_urgency_scoring_tiers():
    critical = forecast_engine.evaluate_replenishment_urgency(
        current_on_hand=5,
        safety_stock_units=12,
        reorder_point_units=35,
        eoq_units=60,
        avg_daily_demand=4.0,
        lead_time_days=6.0,
        unit_cost=Decimal('1500.00'),
        abc_class='A',
    )
    assert critical['needs_replenishment'] is True
    assert critical['urgency'] == 'CRITICAL_STOCKOUT_RISK'
    assert critical['urgency_score'] >= 70
    assert critical['proposed_qty'] == (35 + 60) - 5  # 90
    assert critical['estimated_order_value'] == Decimal('135000.00')

    reorder = forecast_engine.evaluate_replenishment_urgency(
        current_on_hand=28,
        safety_stock_units=12,
        reorder_point_units=35,
        eoq_units=60,
        avg_daily_demand=4.0,
        lead_time_days=6.0,
        unit_cost=Decimal('1500.00'),
        abc_class='B',
    )
    assert reorder['needs_replenishment'] is True
    assert reorder['urgency'] == 'REORDER_NOW'

    planned = forecast_engine.evaluate_replenishment_urgency(
        current_on_hand=80,
        safety_stock_units=12,
        reorder_point_units=35,
        eoq_units=60,
        avg_daily_demand=4.0,
        lead_time_days=6.0,
        unit_cost=Decimal('1500.00'),
        abc_class='C',
    )
    assert planned['needs_replenishment'] is False
    assert planned['urgency'] == 'PLANNED'
    assert planned['proposed_qty'] == 60


def test_validators_reject_invalid_inputs():
    with pytest.raises(DemandForecastError):
        validate_profile_payload({
            'sku': 'AB',
            'part_name': 'Valid Part',
            'seasonal_category': 'AC_COOLING_COMPONENTS',
            'avg_daily_demand': 3,
            'lead_time_days': 5,
            'unit_cost': 500,
        })

    with pytest.raises(DemandForecastError):
        validate_profile_payload({
            'sku': 'SKU-100',
            'part_name': 'Compressor',
            'seasonal_category': 'UNKNOWN_CATEGORY',
            'avg_daily_demand': 3,
            'lead_time_days': 5,
            'unit_cost': 500,
        })

    with pytest.raises(DemandForecastError):
        validate_profile_payload({
            'sku': 'SKU-100',
            'part_name': 'Compressor',
            'seasonal_category': 'AC_COOLING_COMPONENTS',
            'avg_daily_demand': 3,
            'lead_time_days': 5,
            'unit_cost': 500,
            'holding_rate_pct': 150,
        })

    with pytest.raises(DemandForecastError):
        validate_stock_adjustment({'delta': -15}, current_on_hand=10)

    with pytest.raises(DemandForecastError):
        validate_forecast_request({'horizon_months': 18})

    with pytest.raises(DemandForecastError):
        validate_proposal_decision({'status': 'INVALID_STATE'})
