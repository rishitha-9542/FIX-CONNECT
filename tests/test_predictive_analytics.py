"""
FIXCONNECT - Predictive Analytics & Reliability Unit Tests (tests/test_predictive_analytics.py)
Tests Weibull cumulative failure probability, Remaining Useful Life (RUL), and Repair vs. Replace analysis.
"""

import pytest
from backend.services.predictive_analytics_service import PredictiveAnalyticsService


def test_weibull_failure_probability_progression():
    # Day 0 failure probability is 0
    p0 = PredictiveAnalyticsService.calculate_cumulative_failure_probability("WM_DRAIN_PUMP", 0.0)
    assert p0 == 0.0

    # Probability increases monotonically with age
    p_1yr = PredictiveAnalyticsService.calculate_cumulative_failure_probability("WM_DRAIN_PUMP", 365.0)
    p_3yr = PredictiveAnalyticsService.calculate_cumulative_failure_probability("WM_DRAIN_PUMP", 1095.0)
    p_6yr = PredictiveAnalyticsService.calculate_cumulative_failure_probability("WM_DRAIN_PUMP", 2190.0)

    assert 0.0 < p_1yr < p_3yr < p_6yr <= 1.0


def test_remaining_useful_life_calculation():
    # New washing machine (purchased 180 days ago)
    rul_new = PredictiveAnalyticsService.estimate_remaining_useful_life(
        category="Washing Machine",
        subsystem_key="WM_DRAIN_PUMP",
        purchase_date_iso="2026-03-10",
        maintenance_adherence_score=0.9
    )
    assert rul_new["risk_tier"] in ["OPTIMAL_HEALTH", "ELEVATED_WEAR"]
    assert rul_new["estimated_remaining_useful_life_days"] > 200

    # Old washing machine (purchased 5 years / 1825 days ago)
    rul_old = PredictiveAnalyticsService.estimate_remaining_useful_life(
        category="Washing Machine",
        subsystem_key="WM_DRAIN_PUMP",
        purchase_date_iso="2021-09-01",
        maintenance_adherence_score=0.3
    )
    assert rul_old["risk_tier"] == "CRITICAL_FAILURE_IMMINENT"
    assert rul_old["estimated_remaining_useful_life_days"] < 150


def test_repair_vs_replace_economic_decision():
    # Scenario A: 2-year old Washing Machine (Cost ₹35,000, Repair quote ₹2,500) -> PROCEED_WITH_REPAIR
    dec_a = PredictiveAnalyticsService.evaluate_repair_vs_replace_decision(
        appliance_category="Washing Machine",
        appliance_age_years=2.0,
        repair_estimate_inr=2500.0,
        original_purchase_price_inr=35000.0,
        current_market_replacement_price_inr=38000.0
    )
    assert dec_a["recommendation"] == "PROCEED_WITH_REPAIR"

    # Scenario B: 8.5-year old Washing Machine (Expected life 9 yrs, Cost ₹20,000, Repair quote ₹11,000) -> REPLACE_WITH_NEW
    dec_b = PredictiveAnalyticsService.evaluate_repair_vs_replace_decision(
        appliance_category="Washing Machine",
        appliance_age_years=8.5,
        repair_estimate_inr=11000.0,
        original_purchase_price_inr=20000.0,
        current_market_replacement_price_inr=28000.0
    )
    assert dec_b["recommendation"] == "REPLACE_WITH_NEW"
    assert dec_b["five_star_energy_savings_annual_inr"] > 0
