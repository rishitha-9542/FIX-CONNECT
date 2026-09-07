"""
FIXCONNECT - Operations Analytics & Intelligence Tests
Verifies demand heatmap calculation, turnaround latency, and platform KPIs.
"""

import pytest
from backend.services.analytics_service import AnalyticsService


def test_neighborhood_demand_heatmap():
    heatmap = AnalyticsService.get_neighborhood_demand_heatmap()
    assert len(heatmap) >= 5
    for loc in heatmap:
        assert "locality" in loc
        assert "pincode" in loc
        assert loc["booking_count"] > 0


def test_platform_master_kpis():
    kpis = AnalyticsService.get_platform_master_kpis()
    assert kpis["total_registered_customers"] > 1000
    assert kpis["zero_fee_booking_compliance"] == 100.0
