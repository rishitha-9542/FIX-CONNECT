"""
FIXCONNECT - Pure Python Haversine Distance Engine
Calculates great-circle distance between two geographic coordinates on Earth.
Strictly ZERO external map APIs (No Google Maps API, No Mapbox, No OpenStreetMap).
"""

import math


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculates great-circle distance between two points on Earth using the Haversine formula.

    Formula:
        Δlat = rad(lat2 - lat1)
        Δlon = rad(lon2 - lon1)
        a = sin²(Δlat/2) + cos(rad(lat1)) * cos(rad(lat2)) * sin²(Δlon/2)
        c = 2 * atan2(√a, √(1-a))
        d = R * c  (where R = 6371.0 km)

    Returns:
        Distance in kilometers rounded to 2 decimal places.
    """
    try:
        lat1, lon1, lat2, lon2 = float(lat1), float(lon1), float(lat2), float(lon2)
    except (TypeError, ValueError):
        return 0.0

    # If coordinates are identical
    if abs(lat1 - lat2) < 1e-7 and abs(lon1 - lon2) < 1e-7:
        return 0.0

    # Earth radius in kilometers
    EARTH_RADIUS_KM = 6371.0

    # Convert degrees to radians
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    # Haversine formula
    a = (math.sin(delta_phi / 2.0) ** 2 +
         math.cos(phi1) * math.cos(phi2) * (math.sin(delta_lambda / 2.0) ** 2))

    # Clamp 'a' to [0, 1] to avoid float precision overflow in sqrt
    a = min(1.0, max(0.0, a))
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    distance = EARTH_RADIUS_KM * c

    return round(distance, 2)


def calculate_estimated_travel_time(distance_km: float, avg_speed_kmh: float = 25.0, buffer_minutes: int = 10) -> int:
    """
    Estimates doorstep technician travel time in minutes based on distance.
    Assumes realistic Indian city transit average speed (~25 km/h) + standard preparation buffer.
    """
    if distance_km <= 0:
        return buffer_minutes

    transit_hours = distance_km / avg_speed_kmh
    transit_minutes = int(math.ceil(transit_hours * 60))
    total_minutes = transit_minutes + buffer_minutes
    return max(15, total_minutes)


# Convenience alias for recommendation engine
calculate_travel_eta = calculate_estimated_travel_time

