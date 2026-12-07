"""
FIXCONNECT - Field Telemetry Geospatial, ETA Drift & Route Anomaly Engine
Pure deterministic spatial geometry, traffic-band ETA forecasting, SLA risk scoring,
and route deviation anomaly detection. Zero external map API dependencies.
"""

from datetime import datetime, timezone
import math
from typing import Any, Dict, Iterable, List, Optional

from backend.domains.field_telemetry.models import TRAFFIC_BANDS
from backend.domains.field_telemetry.validators import FieldTelemetryValidationError

EARTH_RADIUS_KM = 6371.0

TRAFFIC_BAND_SPEED_KMH: Dict[str, float] = {
    'OFF_PEAK': 32.0,
    'MIDDAY': 26.0,
    'PEAK_MORNING': 19.0,
    'PEAK_EVENING': 17.0,
    'SEVERE_CONGESTION': 12.0,
}

TRAFFIC_BAND_MULTIPLIERS: Dict[str, float] = {
    'OFF_PEAK': 1.00,
    'MIDDAY': 1.15,
    'PEAK_MORNING': 1.45,
    'PEAK_EVENING': 1.60,
    'SEVERE_CONGESTION': 2.05,
}

BASELINE_URBAN_SPEED_KMH = 28.0
DISPATCH_PREP_BUFFER_MIN = 4

MAX_URBAN_TRANSIT_SPEED_KMH = 110.0
DETOUR_BACKTRACK_THRESHOLD_KM = 1.0
STALL_MIN_MINUTES = 15.0
STALL_MAX_MOVEMENT_KM = 0.05


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def calculate_haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates great-circle distance in kilometers using the Haversine formula."""
    lat1_f, lon1_f, lat2_f, lon2_f = float(lat1), float(lon1), float(lat2), float(lon2)
    if abs(lat1_f - lat2_f) < 1e-8 and abs(lon1_f - lon2_f) < 1e-8:
        return 0.0

    phi1 = math.radians(lat1_f)
    phi2 = math.radians(lat2_f)
    d_phi = math.radians(lat2_f - lat1_f)
    d_lambda = math.radians(lon2_f - lon1_f)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * (math.sin(d_lambda / 2.0) ** 2)
    )
    a = min(1.0, max(0.0, a))
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(EARTH_RADIUS_KM * c, 4)


def calculate_haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates great-circle distance in meters."""
    return round(calculate_haversine_km(lat1, lon1, lat2, lon2) * 1000.0, 2)


def calculate_bearing_degrees(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates initial forward azimuth bearing in degrees [0, 360)."""
    lat1_f, lon1_f, lat2_f, lon2_f = float(lat1), float(lon1), float(lat2), float(lon2)
    if abs(lat1_f - lat2_f) < 1e-8 and abs(lon1_f - lon2_f) < 1e-8:
        return 0.0

    phi1 = math.radians(lat1_f)
    phi2 = math.radians(lat2_f)
    d_lambda = math.radians(lon2_f - lon1_f)

    y = math.sin(d_lambda) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(d_lambda)
    deg = (math.degrees(math.atan2(y, x)) + 360.0) % 360.0
    return round(deg, 2)


def bearing_to_compass(bearing_deg: float) -> str:
    """Converts bearing degrees to 8-point compass direction."""
    sectors = ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')
    idx = int(((float(bearing_deg) % 360.0) + 22.5) // 45.0) % 8
    return sectors[idx]


def check_geofence_containment(
    lat: float,
    lon: float,
    zone_center_lat: float,
    zone_center_lon: float,
    radius_meters: int,
) -> Dict[str, Any]:
    """Determines whether a coordinate sits within a circular geo-fence radius."""
    if radius_meters <= 0:
        raise FieldTelemetryValidationError("radius_meters must be positive.")

    dist_m = calculate_haversine_meters(lat, lon, zone_center_lat, zone_center_lon)
    inside = dist_m <= float(radius_meters)
    margin_m = round(float(radius_meters) - dist_m, 2)
    containment_pct = round(min(100.0, max(0.0, (1.0 - (dist_m / float(radius_meters))) * 100.0)), 2)
    return {
        'inside': inside,
        'distance_meters': dist_m,
        'radius_meters': int(radius_meters),
        'margin_meters': margin_m,
        'containment_pct': containment_pct,
    }


def find_matching_geofence(
    lat: float,
    lon: float,
    zones: Iterable[Any],
) -> Optional[Dict[str, Any]]:
    """
    Finds the best matching active geo-fence zone containing (lat, lon).
    If multiple active zones overlap, selects the tightest (smallest distance-to-center ratio, then smallest radius).
    """
    best_match: Optional[Dict[str, Any]] = None
    for zone in zones:
        if not getattr(zone, 'active', True):
            continue
        check = check_geofence_containment(
            lat,
            lon,
            float(zone.center_lat),
            float(zone.center_lon),
            int(zone.radius_meters),
        )
        if not check['inside']:
            continue

        candidate = {
            'zone': zone,
            'containment': check,
            'sort_key': (int(check['radius_meters']), check['distance_meters']),
        }
        if best_match is None or candidate['sort_key'] < best_match['sort_key']:
            best_match = candidate

    if best_match is None:
        return None
    return {
        'zone': best_match['zone'],
        'containment': best_match['containment'],
    }


def infer_traffic_band(at_time: Optional[datetime] = None) -> str:
    """Infers Vijayawada urban traffic band from hour of day (local IST/naive timestamp)."""
    dt = at_time or _utcnow()
    hour_float = dt.hour + (dt.minute / 60.0)
    if 8.5 <= hour_float < 11.0:
        return 'PEAK_MORNING'
    if 17.5 <= hour_float < 20.5:
        return 'PEAK_EVENING'
    if 11.0 <= hour_float < 17.5:
        return 'MIDDAY'
    return 'OFF_PEAK'


def forecast_eta_drift(
    remaining_distance_km: float,
    traffic_band: str = 'MIDDAY',
    baseline_eta_minutes: Optional[int] = None,
    zone_congestion_multiplier: float = 1.0,
) -> Dict[str, Any]:
    """
    Forecasts baseline vs traffic-band-adjusted ETA and drift minutes.
    """
    norm_band = str(traffic_band or 'MIDDAY').strip().upper()
    if norm_band not in TRAFFIC_BANDS:
        raise FieldTelemetryValidationError(
            f"traffic_band must be one of {TRAFFIC_BANDS}."
        )
    dist_km = max(0.0, float(remaining_distance_km))
    zone_mult = max(0.8, min(3.0, float(zone_congestion_multiplier)))

    if dist_km <= 0.05:
        base_eta = 0 if baseline_eta_minutes is None else max(0, int(baseline_eta_minutes))
        return {
            'traffic_band': norm_band,
            'remaining_distance_km': round(dist_km, 3),
            'baseline_eta_minutes': base_eta,
            'projected_eta_minutes': 0,
            'eta_drift_minutes': -base_eta if base_eta > 0 else 0,
            'drift_pct': -100.0 if base_eta > 0 else 0.0,
            'effective_speed_kmh': TRAFFIC_BAND_SPEED_KMH[norm_band],
        }

    computed_baseline = max(
        5,
        int(math.ceil((dist_km / BASELINE_URBAN_SPEED_KMH) * 60.0)) + DISPATCH_PREP_BUFFER_MIN,
    )
    base_eta = computed_baseline if baseline_eta_minutes is None else max(1, int(baseline_eta_minutes))

    band_speed = TRAFFIC_BAND_SPEED_KMH[norm_band]
    effective_speed = round(band_speed / max(1.0, zone_mult), 2)
    projected_eta = max(
        2,
        int(math.ceil((dist_km / max(4.0, effective_speed)) * 60.0)) + DISPATCH_PREP_BUFFER_MIN,
    )
    drift_min = projected_eta - base_eta
    drift_pct = round((drift_min / base_eta) * 100.0, 2) if base_eta > 0 else 0.0

    return {
        'traffic_band': norm_band,
        'remaining_distance_km': round(dist_km, 3),
        'baseline_eta_minutes': base_eta,
        'projected_eta_minutes': projected_eta,
        'eta_drift_minutes': drift_min,
        'drift_pct': drift_pct,
        'effective_speed_kmh': effective_speed,
    }


def score_sla_breach_risk(
    projected_eta_minutes: int,
    eta_drift_minutes: int,
    sla_target_minutes: int = 35,
    elapsed_minutes: float = 0.0,
    route_anomaly_flag: bool = False,
) -> Dict[str, Any]:
    """
    Computes an SLA breach risk score in [0, 100] and risk tier.
    """
    target = max(1, int(sla_target_minutes))
    total_projected = max(0.0, float(elapsed_minutes)) + max(0, int(projected_eta_minutes))
    utilization = total_projected / float(target)

    # Utilization component (0..65): at 100% of SLA target -> 55 pts, 130%+ -> 65 pts
    util_pts = min(65.0, max(0.0, utilization * 55.0))
    # Drift component (0..25): +1 pt per minute of positive drift up to 25
    drift_pts = min(25.0, max(0.0, float(eta_drift_minutes) * 1.25))
    # Anomaly penalty (+15)
    anomaly_pts = 15.0 if route_anomaly_flag else 0.0

    score = round(min(100.0, util_pts + drift_pts + anomaly_pts), 2)

    if score >= 80.0:
        level = 'CRITICAL'
    elif score >= 55.0:
        level = 'HIGH'
    elif score >= 30.0:
        level = 'MEDIUM'
    else:
        level = 'LOW'

    breach_predicted = bool(total_projected > target or score >= 65.0)
    return {
        'sla_risk_score': score,
        'sla_risk_level': level,
        'breach_predicted': breach_predicted,
        'total_projected_minutes': round(total_projected, 2),
        'sla_target_minutes': target,
    }


def detect_route_deviation(
    current_lat: float,
    current_lon: float,
    target_lat: float,
    target_lon: float,
    previous_ping: Optional[Any] = None,
    speed_kmh: float = 0.0,
    checkin_stage: str = 'EN_ROUTE',
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """
    Detects GPS jump anomalies, away-from-target detours, excessive speed, or prolonged stalls.
    """
    curr_ts = now or _utcnow()
    curr_dist_to_target = calculate_haversine_km(current_lat, current_lon, target_lat, target_lon)
    anomaly_codes: List[str] = []
    reasons: List[str] = []
    implied_speed: Optional[float] = None
    delta_to_target: Optional[float] = None

    if float(speed_kmh) > MAX_URBAN_TRANSIT_SPEED_KMH:
        anomaly_codes.append('SPEED_THRESHOLD_EXCEEDED')
        reasons.append(f"Reported speed {round(float(speed_kmh), 1)} km/h exceeds urban limit")

    if previous_ping is not None:
        prev_lat = float(previous_ping.latitude)
        prev_lon = float(previous_ping.longitude)
        prev_dist_to_target = float(previous_ping.distance_to_target_km)
        delta_to_target = round(curr_dist_to_target - prev_dist_to_target, 3)

        step_km = calculate_haversine_km(prev_lat, prev_lon, current_lat, current_lon)
        prev_ts = getattr(previous_ping, 'recorded_at', None)
        if prev_ts is not None:
            elapsed_sec = max(1.0, (curr_ts - prev_ts).total_seconds())
            implied_speed = round((step_km / elapsed_sec) * 3600.0, 2)
            if step_km >= 0.5 and implied_speed > MAX_URBAN_TRANSIT_SPEED_KMH:
                anomaly_codes.append('GPS_JUMP_ANOMALY')
                reasons.append(
                    f"Implied GPS jump speed {implied_speed} km/h over {round(step_km, 2)} km"
                )

            if (
                checkin_stage in ('DISPATCHED', 'EN_ROUTE')
                and elapsed_sec >= (STALL_MIN_MINUTES * 60.0)
                and step_km <= STALL_MAX_MOVEMENT_KM
                and curr_dist_to_target > 0.5
            ):
                anomaly_codes.append('PROLONGED_ROUTE_STALL')
                reasons.append(
                    f"Stationary for {round(elapsed_sec / 60.0, 1)} mins with {round(curr_dist_to_target, 2)} km remaining"
                )

        if (
            checkin_stage in ('DISPATCHED', 'EN_ROUTE')
            and prev_dist_to_target > 0.5
            and delta_to_target > DETOUR_BACKTRACK_THRESHOLD_KM
        ):
            anomaly_codes.append('AWAY_FROM_TARGET_DETOUR')
            reasons.append(
                f"Moved {delta_to_target} km further from customer target"
            )

    return {
        'deviation_detected': len(anomaly_codes) > 0,
        'anomaly_codes': anomaly_codes,
        'deviation_reason': '; '.join(reasons) if reasons else None,
        'distance_to_target_km': round(curr_dist_to_target, 3),
        'implied_speed_kmh': implied_speed,
        'delta_distance_to_target_km': delta_to_target,
    }
