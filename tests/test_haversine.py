"""
FIXCONNECT - Haversine Distance Engine Tests
Validates mathematical calculations for Vijayawada coordinates without external maps APIs.
"""

from backend.utils.haversine import haversine_distance, calculate_estimated_travel_time


def test_haversine_benz_circle_to_governorpet():
    """
    Benz Circle: 16.5062 N, 80.6480 E
    Governorpet: 16.5135 N, 80.6275 E
    Expected distance: ~2.3 km
    """
    lat1, lon1 = 16.5062, 80.6480
    lat2, lon2 = 16.5135, 80.6275
    distance = haversine_distance(lat1, lon1, lat2, lon2)
    assert 2.0 <= distance <= 2.6
    assert isinstance(distance, float)


def test_haversine_identical_coordinates():
    """Identical points return 0.0 km distance."""
    lat, lon = 16.5062, 80.6480
    distance = haversine_distance(lat, lon, lat, lon)
    assert distance == 0.0


def test_haversine_invalid_coordinates():
    """Invalid or none coordinates safely return 0.0 without crashing."""
    assert haversine_distance(None, None, 16.5, 80.5) == 0.0
    assert haversine_distance("invalid", 80.5, 16.5, 80.5) == 0.0


def test_estimated_travel_time():
    """Travel time attaches realistic speed and buffer minutes."""
    eta_5km = calculate_estimated_travel_time(5.0)
    assert eta_5km >= 15  # 5km / 25km/h = 12 mins + 10 mins buffer = 22 mins
