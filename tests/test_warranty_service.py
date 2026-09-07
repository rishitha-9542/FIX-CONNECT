"""
FIXCONNECT - 30-Day Warranty Governance Tests
Verifies 30-day post-service warranty calculation and zero-fee re-service claim authorization.
"""

from datetime import datetime, timezone, timedelta
import pytest
from backend.services.warranty_service import WarrantyService


def test_warranty_status_within_30_days():
    recent_completion = (datetime.now(timezone.utc) - timedelta(days=5)).isoformat()
    status = WarrantyService.check_warranty_status(recent_completion)
    assert status["is_warranty_active"] is True
    assert status["days_remaining"] == 25


def test_warranty_status_expired_after_30_days():
    old_completion = (datetime.now(timezone.utc) - timedelta(days=35)).isoformat()
    status = WarrantyService.check_warranty_status(old_completion)
    assert status["is_warranty_active"] is False
    assert status["days_remaining"] == 0


def test_file_warranty_claim_zero_fee():
    recent_completion = (datetime.now(timezone.utc) - timedelta(days=12)).isoformat()
    ok, claim = WarrantyService.file_warranty_claim(
        original_booking_id="BK-9820",
        customer_id=1,
        technician_id=4,
        symptom="Water leakage from inlet pipe joint",
        description="Joint clamp loosened after 10 days of service.",
        completed_at_iso=recent_completion
    )
    assert ok is True
    assert claim["is_covered"] is True
    assert claim["inspection_fee_charged"] == 0.0
    assert claim["labor_fee_charged"] == 0.0
    assert "revisit_booking_id" in claim
