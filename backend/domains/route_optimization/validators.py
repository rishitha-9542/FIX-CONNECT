"""
FIXCONNECT - Route Optimization Validators & Exceptions
"""

from datetime import datetime


ALLOWED_SHIFTS = {'MORNING', 'AFTERNOON', 'EVENING', 'FULL_DAY'}
ALLOWED_WAVE_STATUSES = {'DRAFT', 'OPTIMIZED', 'DISPATCHED', 'COMPLETED'}
ALLOWED_STOP_STATUSES = {'PLANNED', 'EN_ROUTE', 'COMPLETED', 'SKIPPED'}
ALLOWED_CLAIM_DECISIONS = {'APPROVED', 'FLAGGED', 'REJECTED'}


class RouteOptimizationError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class RouteValidationError(RouteOptimizationError):
    status_code = 422


class RouteNotFoundError(RouteOptimizationError):
    status_code = 404


def validate_coordinates(lat, lon) -> tuple[float, float]:
    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError) as exc:
        raise RouteValidationError("latitude and longitude must be numeric") from exc
    if not (6.0 <= lat_f <= 37.5 and 68.0 <= lon_f <= 97.5):
        raise RouteValidationError("Coordinates must fall within Indian service bounds (lat 6..37.5, lon 68..97.5)")
    return round(lat_f, 6), round(lon_f, 6)


def validate_wave_payload(data: dict) -> dict:
    if not isinstance(data, dict):
        raise RouteValidationError("JSON body required")
    service_date = str(data.get('service_date') or '').strip()
    try:
        datetime.strptime(service_date, '%Y-%m-%d')
    except ValueError as exc:
        raise RouteValidationError("service_date must use YYYY-MM-DD format") from exc

    zone = str(data.get('zone_name') or '').strip()
    if len(zone) < 2:
        raise RouteValidationError("zone_name must be at least 2 characters")

    shift = str(data.get('shift_window') or 'MORNING').strip().upper()
    if shift not in ALLOWED_SHIFTS:
        raise RouteValidationError(f"Invalid shift_window '{shift}'")

    d_lat, d_lon = validate_coordinates(data.get('depot_lat', 16.5062), data.get('depot_lon', 80.6480))
    return {
        'service_date': service_date,
        'zone_name': zone[:64],
        'shift_window': shift,
        'depot_lat': d_lat,
        'depot_lon': d_lon,
    }


def validate_stop_payload(data: dict) -> dict:
    if not isinstance(data, dict):
        raise RouteValidationError("JSON body required")
    try:
        tech_id = int(data.get('technician_id'))
    except (TypeError, ValueError) as exc:
        raise RouteValidationError("technician_id must be an integer") from exc
    if tech_id < 1:
        raise RouteValidationError("technician_id must be positive")

    booking_id = str(data.get('booking_id') or '').strip()
    if len(booking_id) < 3:
        raise RouteValidationError("booking_id is required")

    area = str(data.get('customer_area') or 'Vijayawada').strip()[:80]
    lat, lon = validate_coordinates(data.get('latitude', 16.512), data.get('longitude', 80.635))
    duration = int(data.get('service_duration_min', 45))
    if duration < 15 or duration > 240:
        raise RouteValidationError("service_duration_min must be between 15 and 240")

    return {
        'technician_id': tech_id,
        'booking_id': booking_id[:32],
        'customer_area': area,
        'latitude': lat,
        'longitude': lon,
        'service_duration_min': duration,
    }


def validate_mileage_payload(data: dict) -> dict:
    try:
        tech_id = int(data.get('technician_id'))
        start_km = float(data.get('odometer_start_km'))
        end_km = float(data.get('odometer_end_km'))
    except (TypeError, ValueError) as exc:
        raise RouteValidationError("technician_id, odometer_start_km, and odometer_end_km must be numeric") from exc

    if start_km < 0 or end_km <= start_km:
        raise RouteValidationError("odometer_end_km must exceed odometer_start_km")
    if end_km - start_km > 350.0:
        raise RouteValidationError("Single-wave claimed mileage cannot exceed 350 km")

    return {
        'technician_id': tech_id,
        'odometer_start_km': round(start_km, 1),
        'odometer_end_km': round(end_km, 1),
        'claimed_distance_km': round(end_km - start_km, 2),
    }
