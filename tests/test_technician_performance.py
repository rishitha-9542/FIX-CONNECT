"""
FixConnect - Technician Performance Analytics Test Suite
Tests composite scorecard evaluation, MTTR calculation, on-time percentage,
and monthly incentive bonus tiers.
"""

import pytest
from backend.services.technician_performance_analytics_service import (
    TechnicianPerformanceAnalyticsService,
    technician_performance_service
)


class TestTechnicianPerformanceAnalyticsService:

    @pytest.fixture
    def service(self):
        return TechnicianPerformanceAnalyticsService()

    def test_compute_composite_kpi_top_gun_bonus(self, service):
        # 65 completed jobs, 63 on-time (96.9%), 63 FTFR (96.9%), MTTR ~45m
        res = service.compute_composite_kpi_score(
            technician_id=101,
            total_jobs_completed=65,
            jobs_on_time=63,
            first_time_fixes=63,
            total_job_duration_minutes=2925.0,  # 45 min avg
            positive_reviews_count=60,
            negative_reviews_count=1
        )
        assert res["total_jobs"] == 65
        assert res["first_time_fix_percentage"] > 95.0
        assert res["on_time_percentage"] > 95.0
        assert res["mean_time_to_repair_minutes"] == 45.0
        assert res["composite_kpi_score"] >= 90.0
        assert res["performance_rating"] == "EXEMPLARY"
        assert res["eligible_bonus_inr"] == 7500.0
        assert res["bonus_title"] == "Top Gun Diamond Bonus"

    def test_compute_composite_kpi_silver_bonus(self, service):
        # 30 completed jobs, 27 on-time (90%), 28 FTFR (93.3%)
        res = service.compute_composite_kpi_score(
            technician_id=102,
            total_jobs_completed=30,
            jobs_on_time=27,
            first_time_fixes=28,
            total_job_duration_minutes=1800.0,
            positive_reviews_count=25,
            negative_reviews_count=2
        )
        assert res["eligible_bonus_inr"] == 2000.0
        assert res["bonus_title"] == "Silver Consistency Bonus"

    def test_compute_composite_kpi_zero_jobs(self, service):
        res = service.compute_composite_kpi_score(103, 0, 0, 0, 0.0, 0, 0)
        assert res["total_jobs"] == 0
        assert res["eligible_bonus_inr"] == 0.0
