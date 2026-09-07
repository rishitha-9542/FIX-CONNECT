"""
FixConnect - Fleet Telematics & Travel Allowance (TA/DA) Test Suite
Tests trip segment logging, fuel allowance calculation (Rs 3.50/km),
railway crossing delay tracking, and end-of-day TA/DA settlements.
"""

import pytest
from datetime import date
from backend.services.fleet_telematics_service import (
    FleetTelematicsService,
    fleet_telematics_service
)


class TestFleetTelematicsService:

    @pytest.fixture
    def service(self):
        return FleetTelematicsService()

    def test_record_trip_segment_standard(self, service):
        # 10 km trip between Benz Circle and Auto Nagar
        res = service.record_trip_segment(
            technician_id=101,
            booking_id=8001,
            start_ward="WARD_18_BENZ_CIRCLE",
            end_ward="WARD_28_AUTO_NAGAR",
            odometer_start_km=14200.0,
            odometer_end_km=14210.5,
            duration_minutes=25.0,
            max_speed_recorded_kmh=42.0,
            crossed_railway_gate=None,
            gate_wait_minutes=0.0
        )
        assert res["distance_km"] == 10.5
        assert res["fuel_allowance_inr"] == round(10.5 * 3.50, 2)
        assert res["speeding_violation"] is False

    def test_record_trip_segment_speeding_detection(self, service):
        # 60 km/h in commercial corridor (limit 45 km/h + 10 margin = 55 km/h)
        res = service.record_trip_segment(
            technician_id=102,
            booking_id=8002,
            start_ward="WARD_07_GOVERNORPET",
            end_ward="WARD_08_BESANT_ROAD",
            odometer_start_km=8900.0,
            odometer_end_km=8903.0,
            duration_minutes=6.0,
            max_speed_recorded_kmh=62.0
        )
        assert res["speeding_violation"] is True

    def test_record_trip_segment_railway_delay(self, service):
        res = service.record_trip_segment(
            technician_id=103,
            booking_id=8003,
            start_ward="WARD_10_MACHAVARAM",
            end_ward="WARD_29_MADHURANAGAR",
            odometer_start_km=5500.0,
            odometer_end_km=5505.0,
            duration_minutes=35.0,
            max_speed_recorded_kmh=35.0,
            crossed_railway_gate="RC_MADHURANAGAR",
            gate_wait_minutes=18.0
        )
        assert res["railway_crossing"] == "RC_MADHURANAGAR"
        assert res["railway_delay_minutes"] == 18.0

    def test_compute_daily_ta_da_settlement(self, service):
        today = date.today()
        # Log two trips for tech 101: 10 km + 15 km = 25 km
        service.record_trip_segment(101, 8001, "W18", "W28", 100.0, 110.0, 20.0, 40.0, trip_date=today)
        service.record_trip_segment(101, 8002, "W28", "W07", 110.0, 125.0, 30.0, 42.0, trip_date=today)

        settlement = service.compute_daily_ta_da_settlement(101, target_date=today, duty_hours=8.0)
        assert settlement["total_trips_logged"] == 2
        assert settlement["total_kilometers"] == 25.0
        # Fuel: 25 km * 3.50 = 87.50, Meal allowance: 150.00 -> Net: 237.50
        assert settlement["fuel_reimbursement_inr"] == 87.50
        assert settlement["meal_allowance_inr"] == 150.00
        assert settlement["net_payable_amount_inr"] == 237.50
