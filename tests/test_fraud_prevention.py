"""
FIXCONNECT - Fraud Prevention & Integrity Unit Tests (tests/test_fraud_prevention.py)
Tests velocity anomaly detection, sub-12m unverified completions, and part pricing guardrails.
"""

import pytest
from datetime import datetime, timezone, timedelta
from backend.services.fraud_prevention_service import FraudPreventionService, FraudRiskLevel


def test_transit_velocity_plausible_vs_impossible():
    t1 = datetime(2026, 9, 10, 10, 0, 0, tzinfo=timezone.utc).isoformat()

    # Case A: 3.5 km traveled in 15 minutes (Speed = 14 km/h) -> Plausible
    t2_plausible = datetime(2026, 9, 10, 10, 15, 0, tzinfo=timezone.utc).isoformat()
    res_ok = FraudPreventionService.verify_transit_velocity(
        technician_id=1,
        prev_lat=16.5062, prev_lon=80.6480, prev_timestamp_iso=t1,
        current_lat=16.5210, current_lon=80.6190, current_timestamp_iso=t2_plausible,
        booking_id="BK-FRAUD-01"
    )
    assert res_ok["is_valid"] is True
    assert res_ok["is_flagged"] is False

    # Case B: 3.5 km traveled in 1 minute (Speed = 210 km/h) -> Impossible GPS Spoofing
    t2_impossible = datetime(2026, 9, 10, 10, 1, 0, tzinfo=timezone.utc).isoformat()
    res_bad = FraudPreventionService.verify_transit_velocity(
        technician_id=1,
        prev_lat=16.5062, prev_lon=80.6480, prev_timestamp_iso=t1,
        current_lat=16.5210, current_lon=80.6190, current_timestamp_iso=t2_impossible,
        booking_id="BK-FRAUD-02"
    )
    assert res_bad["is_valid"] is False
    assert res_bad["is_flagged"] is True


def test_rapid_unverified_job_completion():
    t_start = datetime(2026, 9, 10, 11, 0, 0, tzinfo=timezone.utc).isoformat()
    # Marked complete 6 minutes later WITHOUT customer OTP
    t_rapid = datetime(2026, 9, 10, 11, 6, 0, tzinfo=timezone.utc).isoformat()

    res = FraudPreventionService.verify_job_duration(
        booking_id="BK-RAPID-01",
        technician_id=2,
        arrival_time_iso=t_start,
        completion_time_iso=t_rapid,
        has_otp_verified=False
    )
    assert res["is_valid"] is False
    assert res["risk_level"] == "CRITICAL_BLOCK"


def test_part_pricing_guardrail():
    # Catalog price ₹1000. Quoted ₹1200 (+20%) -> Approved (under 25% max)
    res_ok = FraudPreventionService.verify_part_pricing_guardrail(
        part_sku="PRT-WM-001",
        catalog_base_price=1000.0,
        quoted_price=1200.0,
        booking_id="BK-PRC-01",
        technician_id=3
    )
    assert res_ok["is_approved"] is True

    # Catalog price ₹1000. Quoted ₹1500 (+50%) -> Rejected & capped
    res_bad = FraudPreventionService.verify_part_pricing_guardrail(
        part_sku="PRT-WM-001",
        catalog_base_price=1000.0,
        quoted_price=1500.0,
        booking_id="BK-PRC-02",
        technician_id=3
    )
    assert res_bad["is_approved"] is False
    assert res_bad["max_allowed_price"] == 1250.0
