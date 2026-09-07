"""
FixConnect - Dynamic Pricing & Demand Elasticity Test Suite
Tests seasonal demand multipliers, festival surge indices (Dasara/Sankranti),
and fairness caps (max 1.35x), with guarantee of zero surge under 30-day warranty.
"""

import pytest
from datetime import datetime
from backend.services.dynamic_pricing_engine import (
    DynamicPricingEngine,
    dynamic_pricing_engine
)


class TestDynamicPricingEngine:

    @pytest.fixture
    def engine(self):
        return DynamicPricingEngine()

    def test_evaluate_demand_surge_peak_summer(self, engine):
        # May 15 (Heatwave peak)
        may_dt = datetime(2026, 5, 15, 14, 0)
        res = engine.evaluate_demand_surge("AIR_CONDITIONER", 15, 5, target_date=may_dt)
        assert res["seasonal_multiplier"] == 1.65
        assert res["composite_surge_multiplier"] <= 1.35  # Enforces 1.35x statutory cap
        assert res["is_surge_active"] is True

    def test_evaluate_demand_surge_dasara_festival(self, engine):
        # October 15 (Dasara Kanaka Durga festival)
        dasara_dt = datetime(2026, 10, 15, 11, 0)
        res = engine.evaluate_demand_surge("REFRIGERATOR", 8, 4, target_date=dasara_dt)
        assert res["festival_detected"] == "Vijayawada Kanaka Durga Dasara Utsavalu"
        assert res["festival_multiplier"] == 1.20

    def test_compute_adjusted_labor_price_standard(self, engine):
        nov_dt = datetime(2026, 11, 10, 11, 0)
        res = engine.compute_adjusted_labor_price(
            base_labor_inr=500.0,
            appliance_type="AIR_CONDITIONER",
            current_active_bookings_in_ward=3,
            available_technicians_in_ward=5,
            is_repeat_warranty=False,
            target_date=nov_dt
        )
        assert res["base_labor"] == 500.0
        assert res["final_labor_inr"] >= 500.0

    def test_compute_adjusted_labor_price_30_day_warranty_zeroing(self, engine):
        # During peak season, if it's a 30-day warranty revisit, labor MUST be Rs 0.00!
        may_dt = datetime(2026, 5, 15, 14, 0)
        res = engine.compute_adjusted_labor_price(
            base_labor_inr=899.0,
            appliance_type="AIR_CONDITIONER",
            current_active_bookings_in_ward=20,
            available_technicians_in_ward=2,
            is_repeat_warranty=True,
            target_date=may_dt
        )
        assert res["final_labor_inr"] == 0.0
        assert res["surge_amount"] == 0.0
        assert "Zero Surge" in res["notes"]
