"""
FixConnect - Service Capacity Forecaster Test Suite
Tests Holt's linear exponential smoothing demand forecasting for Vijayawada wards
and optimal technician roster capacity recommendations.
"""

import pytest
from backend.services.service_capacity_forecaster import (
    ServiceCapacityForecaster,
    service_capacity_forecaster
)


class TestServiceCapacityForecaster:

    @pytest.fixture
    def forecaster(self):
        return ServiceCapacityForecaster()

    def test_forecast_ward_demand_upward_trend(self, forecaster):
        # Increasing trend heading into summer (10, 12, 14, 16, 18, 20 bookings/day)
        history = [10, 12, 14, 16, 18, 20]
        res = forecaster.forecast_ward_demand("WARD_18_BENZ_CIRCLE", history, forecast_days_ahead=7)
        assert res["ward_id"] == "WARD_18_BENZ_CIRCLE"
        assert res["forecasted_horizon_days"] == 7
        assert len(res["daily_demand_forecast"]) == 7
        # Future predictions should exceed starting demand
        assert res["daily_demand_forecast"][0] >= 18
        assert res["recommended_technicians"] >= 4

    def test_forecast_ward_demand_empty_history(self, forecaster):
        res = forecaster.forecast_ward_demand("WARD_EMPTY", [])
        assert res["ward_id"] == "WARD_EMPTY"
        assert res["required_technicians"] >= 1
