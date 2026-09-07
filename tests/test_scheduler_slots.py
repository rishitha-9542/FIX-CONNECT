"""
FIXCONNECT - Appointment Scheduler & Route Dispatcher Tests
Verifies standard appointment windows, travel estimates across Vijayawada, and conflict prevention.
"""

import pytest
from backend.services.scheduler_service import SchedulerService, haversine_distance_km


def test_travel_distance_and_transit_calculation():
    # Benz Circle to Governorpet (~2.5 to 3.5 km)
    estimate = SchedulerService.calculate_travel_estimate("Benz Circle", "Governorpet")
    assert estimate["distance_km"] > 0
    assert estimate["estimated_transit_minutes"] >= 15
    assert estimate["feasible_within_buffer"] is True


def test_slot_reservation_and_double_booking_prevention():
    tech_id = 4
    test_date = "2026-10-15"
    time_slot = "09:00 AM - 11:00 AM"

    # First reservation should succeed
    ok1, msg1 = SchedulerService.reserve_slot(tech_id, test_date, time_slot, "BK-TEST-1", "Benz Circle")
    assert ok1 is True

    # Duplicate reservation for the same tech on the same date/slot MUST FAIL
    ok2, msg2 = SchedulerService.reserve_slot(tech_id, test_date, time_slot, "BK-TEST-2", "Governorpet")
    assert ok2 is False
    assert "already booked" in msg2

    # Release slot
    released = SchedulerService.release_slot(tech_id, test_date, time_slot)
    assert released is True

    # Re-booking after release should succeed
    ok3, msg3 = SchedulerService.reserve_slot(tech_id, test_date, time_slot, "BK-TEST-3", "Governorpet")
    assert ok3 is True
