"""
FIXCONNECT - Vijayawada Geofencing & VRP Route Optimization Tests (tests/test_vijayawada_geo.py)
Validates ward lookup, Haversine spherical distance, congestion modeling, and TSP optimization.
"""

import pytest
from datetime import datetime
from backend.services.vijayawada_geo_service import VijayawadaGeoService


def test_ward_lookup_and_count():
    wards = VijayawadaGeoService.list_all_wards()
    assert len(wards) >= 30
    w22 = VijayawadaGeoService.get_ward(22)
    assert w22 is not None
    assert "Benz Circle" in w22["name"]
    assert w22["zone"] == "Circle III"
    assert w22["pincode"] == "520010"


def test_find_nearest_ward_from_coordinates():
    # Near Trendset Mall, Benz Circle (16.5062, 80.6480)
    ward, dist = VijayawadaGeoService.find_nearest_ward(16.5062, 80.6480)
    assert ward["ward_number"] == 22
    assert dist < 0.1  # Virtually identical

    # Near One Town Brahmin Street (16.5210, 80.6190)
    ward_ot, dist_ot = VijayawadaGeoService.find_nearest_ward(16.5215, 80.6195)
    assert ward_ot["ward_number"] == 7
    assert dist_ot < 0.2


def test_haversine_distance_calculation():
    # Distance between Benz Circle (16.5062, 80.6480) and One Town (16.5210, 80.6190)
    dist_km = VijayawadaGeoService.haversine_km(16.5062, 80.6480, 16.5210, 80.6190)
    # Expected straight line distance ~3.5 km
    assert 3.0 <= dist_km <= 4.2


def test_travel_time_with_peak_hour_congestion():
    # Morning peak (10:00 AM)
    morning_time = datetime(2026, 9, 10, 10, 0)
    res_morning = VijayawadaGeoService.calculate_travel_time_minutes(
        16.5062, 80.6480, 16.5210, 80.6190, departure_time=morning_time
    )
    assert res_morning["traffic_tier"] == "HEAVY_MORNING_PEAK"
    assert res_morning["congestion_factor"] >= 1.40

    # Afternoon lull (02:00 PM)
    afternoon_time = datetime(2026, 9, 10, 14, 0)
    res_afternoon = VijayawadaGeoService.calculate_travel_time_minutes(
        16.5062, 80.6480, 16.5210, 80.6190, departure_time=afternoon_time
    )
    assert res_afternoon["traffic_tier"] == "MODERATE_AFTERNOON"
    assert res_afternoon["estimated_minutes"] < res_morning["estimated_minutes"]


def test_technician_vrp_route_optimization():
    # Start: Auto Nagar Hub (16.5110, 80.6780)
    # 4 jobs scattered across Vijayawada:
    # Stop A: Patamata (16.5020, 80.6580)
    # Stop B: One Town (16.5210, 80.6190)
    # Stop C: Benz Circle (16.5062, 80.6480)
    # Stop D: Bhavanipuram (16.5262, 80.5985)
    stops = [
        {"id": "JOB-1", "customer_name": "Rishi", "latitude": 16.5210, "longitude": 80.6190},
        {"id": "JOB-2", "customer_name": "Priya", "latitude": 16.5020, "longitude": 80.6580},
        {"id": "JOB-3", "customer_name": "Anjali", "latitude": 16.5262, "longitude": 80.5985},
        {"id": "JOB-4", "customer_name": "Kiran", "latitude": 16.5062, "longitude": 80.6480}
    ]

    vrp_result = VijayawadaGeoService.optimize_technician_day_route(
        start_lat=16.5110,
        start_lon=80.6780,
        job_stops=stops
    )

    assert vrp_result["stops_count"] == 4
    assert len(vrp_result["optimized_stops"]) == 4
    assert vrp_result["total_travel_km"] > 0
    assert vrp_result["total_transit_minutes"] > 0
    # From Auto Nagar, first closest should be Patamata (JOB-2)
    assert vrp_result["optimized_stops"][0]["id"] == "JOB-2"
