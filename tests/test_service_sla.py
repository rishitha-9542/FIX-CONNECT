"""
FixConnect - Service SLA Engine & Milestone Tracker Test Suite
Tests SLA clock initialization, milestone stage duration tracking,
breach alert logging, and delay compensation voucher credit issuing.
"""

import pytest
from datetime import datetime, timedelta
from backend.services.service_sla_engine import (
    ServiceSLAEngine,
    service_sla_engine
)


class TestServiceSLAEngine:

    @pytest.fixture
    def engine(self):
        return ServiceSLAEngine()

    def test_initialize_booking_sla_clock(self, engine):
        start_time = datetime(2026, 9, 6, 10, 0)
        res = engine.initialize_booking_sla_clock(
            booking_id=5001,
            customer_id=1,
            ward_id="WARD_18",
            priority_tier="P1_HIGH_PRIORITY",
            created_dt=start_time
        )
        assert res["booking_id"] == 5001
        assert res["current_status"] == "PENDING"
        assert res["sla_targets_mins"]["STAGE_1_ASSIGNMENT"] == 15
        assert res["is_breached"] is False

    def test_milestone_transition_within_sla(self, engine):
        t0 = datetime(2026, 9, 6, 10, 0)
        engine.initialize_booking_sla_clock(5002, 1, "WARD_18", created_dt=t0)

        # Assigned 8 minutes later (allowed 15m)
        t1 = t0 + timedelta(minutes=8)
        res1 = engine.record_milestone_transition(5002, "ASSIGNED", transition_dt=t1)
        assert res1["stage_breached"] is False
        assert res1["overall_breached"] is False
        assert res1["stage_duration_minutes"] == 8.0

    def test_milestone_transition_breached_with_compensation(self, engine):
        t0 = datetime(2026, 9, 6, 10, 0)
        engine.initialize_booking_sla_clock(5003, 1, "WARD_18", created_dt=t0)

        # Stage 1: PENDING -> ASSIGNED takes 50 minutes (allowed 15m -> overdue by 35m)
        t1 = t0 + timedelta(minutes=50)
        res = engine.record_milestone_transition(5003, "ASSIGNED", transition_dt=t1)

        assert res["stage_breached"] is True
        assert res["overall_breached"] is True
        assert res["compensation_awarded"] is True

    def test_ward_compliance_report(self, engine):
        t0 = datetime(2026, 9, 6, 10, 0)
        # 1 compliant booking
        engine.initialize_booking_sla_clock(6001, 1, "WARD_01", created_dt=t0)
        engine.record_milestone_transition(6001, "ASSIGNED", transition_dt=t0 + timedelta(minutes=5))

        # 1 breached booking
        engine.initialize_booking_sla_clock(6002, 2, "WARD_01", created_dt=t0)
        engine.record_milestone_transition(6002, "ASSIGNED", transition_dt=t0 + timedelta(minutes=60))

        report = engine.get_ward_compliance_report()
        assert report["total_monitored"] == 2
        assert report["compliant_count"] == 1
        assert report["overall_compliance_rate_percent"] == 50.0
        assert report["compensation_disbursed_inr"] == 100.0
