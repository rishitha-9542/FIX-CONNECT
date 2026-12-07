"""
Unit tests for Field Telemetry & Geo-Fence Check-In domain:
- India & Vijayawada metro coordinate bounds validation
- Check-in stage transition state rules
- Pre-repair electrical & PPE safety checklist validation
- Haversine distance, bearing, geo-fence containment, and tightest zone selection
- Traffic-band ETA drift forecasting & SLA breach risk scoring
- Route deviation anomaly detection (GPS jumps, detours, stalls, overspeed)
"""

from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from backend.domains.field_telemetry.geo_eta_engine import (
    bearing_to_compass,
    calculate_bearing_degrees,
    calculate_haversine_km,
    calculate_haversine_meters,
    check_geofence_containment,
    detect_route_deviation,
    find_matching_geofence,
    forecast_eta_drift,
    infer_traffic_band,
    score_sla_breach_risk,
)
from backend.domains.field_telemetry.validators import (
    FieldTelemetryConflictError,
    FieldTelemetryValidationError,
    evaluate_safety_checklist,
    validate_coordinates,
    validate_safety_checklist_payload,
    validate_stage_transition,
    validate_zone_create_payload,
)


def test_coordinate_bounds_india_and_vijayawada():
    # Valid Benz Circle, Vijayawada
    lat, lon = validate_coordinates(16.5062, 80.6480, city="Vijayawada")
    assert lat == 16.5062
    assert lon == 80.648

    # Valid Hyderabad inside India bounds when city is not Vijayawada
    h_lat, h_lon = validate_coordinates(17.3850, 78.4867, city="Hyderabad")
    assert h_lat == 17.385

    # Hyderabad rejected when strict_vijayawada=True or city="Vijayawada"
    with pytest.raises(FieldTelemetryValidationError):
        validate_coordinates(17.3850, 78.4867, city="Vijayawada")

    # Outside India bounds (London)
    with pytest.raises(FieldTelemetryValidationError):
        validate_coordinates(51.5074, -0.1278, city="Hyderabad")

    # Non-finite / boolean rejected
    with pytest.raises(FieldTelemetryValidationError):
        validate_coordinates(float("nan"), 80.6480, city="Vijayawada")
    with pytest.raises(FieldTelemetryValidationError):
        validate_coordinates(True, 80.6480, city="Vijayawada")


def test_checkin_stage_transition_rules():
    assert validate_stage_transition(None, "DISPATCHED") == "DISPATCHED"
    assert validate_stage_transition(None, "EN_ROUTE") == "EN_ROUTE"
    assert validate_stage_transition("EN_ROUTE", "EN_ROUTE") == "EN_ROUTE"
    assert validate_stage_transition("EN_ROUTE", "GEOFENCE_ENTERED") == "GEOFENCE_ENTERED"
    assert validate_stage_transition("GEOFENCE_ENTERED", "ON_SITE_ARRIVED") == "ON_SITE_ARRIVED"
    assert validate_stage_transition("ON_SITE_ARRIVED", "WORK_STARTED") == "WORK_STARTED"
    assert validate_stage_transition("WORK_STARTED", "COMPLETED") == "COMPLETED"

    # Illegal jumps or backward transitions
    for prev_s, next_s in (
        (None, "COMPLETED"),
        ("DISPATCHED", "WORK_STARTED"),
        ("EN_ROUTE", "WORK_STARTED"),
        ("ON_SITE_ARRIVED", "EN_ROUTE"),
        ("WORK_STARTED", "ON_SITE_ARRIVED"),
        ("COMPLETED", "WORK_STARTED"),
    ):
        with pytest.raises(FieldTelemetryConflictError):
            validate_stage_transition(prev_s, next_s)


def test_safety_checklist_evaluation_and_validation():
    ok = evaluate_safety_checklist(
        line_voltage_v=230.0,
        neutral_earth_voltage_v=1.2,
        earthing_status="PROPER",
        mcb_isolated=True,
        ppe_insulated_gloves=True,
        ppe_dielectric_boots=True,
        leakage_current_ma=2.5,
        refrigerant_leak_check_ok=True,
    )
    assert ok["passed"] is True
    assert ok["safety_score_pct"] == 100.0
    assert ok["failure_reasons"] == []

    unsafe = evaluate_safety_checklist(
        line_voltage_v=268.0,
        neutral_earth_voltage_v=14.5,
        earthing_status="OPEN_GROUND",
        mcb_isolated=False,
        ppe_insulated_gloves=True,
        ppe_dielectric_boots=False,
        leakage_current_ma=42.0,
        refrigerant_leak_check_ok=False,
    )
    assert unsafe["passed"] is False
    assert unsafe["checks_passed"] == 1
    assert unsafe["safety_score_pct"] == 12.5
    assert len(unsafe["failure_reasons"]) == 7

    with pytest.raises(FieldTelemetryValidationError):
        validate_safety_checklist_payload({
            "booking_id": "BK-1001",
            "line_voltage_v": 650,
            "neutral_earth_voltage_v": 1.0,
            "earthing_status": "PROPER",
            "mcb_isolated": True,
            "ppe_insulated_gloves": True,
            "ppe_dielectric_boots": True,
        })


def test_haversine_bearing_and_geofence_containment():
    # Benz Circle (16.5062, 80.6480) to One Town (16.5210, 80.6190) ~ 3.5 km WNW
    dist_km = calculate_haversine_km(16.5062, 80.6480, 16.5210, 80.6190)
    assert 3.0 <= dist_km <= 4.0
    assert calculate_haversine_km(16.5062, 80.6480, 16.5062, 80.6480) == 0.0

    bearing = calculate_bearing_degrees(16.5062, 80.6480, 16.5210, 80.6190)
    assert 285.0 <= bearing <= 310.0
    assert bearing_to_compass(bearing) in ("W", "NW")

    inside = check_geofence_containment(16.5070, 80.6485, 16.5062, 80.6480, radius_meters=500)
    assert inside["inside"] is True
    assert inside["distance_meters"] < 200.0
    assert inside["margin_meters"] > 300.0

    outside = check_geofence_containment(16.5210, 80.6190, 16.5062, 80.6480, radius_meters=500)
    assert outside["inside"] is False
    assert outside["margin_meters"] < 0.0

    zones = [
        SimpleNamespace(id=1, zone_code="Z-WIDE", center_lat=16.5062, center_lon=80.6480, radius_meters=2000, active=True),
        SimpleNamespace(id=2, zone_code="Z-TIGHT", center_lat=16.5065, center_lon=80.6482, radius_meters=300, active=True),
        SimpleNamespace(id=3, zone_code="Z-OFF", center_lat=16.5065, center_lon=80.6482, radius_meters=100, active=False),
    ]
    matched = find_matching_geofence(16.5066, 80.6483, zones)
    assert matched is not None
    assert matched["zone"].zone_code == "Z-TIGHT"


def test_eta_drift_forecasting_and_sla_risk_scoring():
    assert infer_traffic_band(datetime(2026, 12, 7, 9, 30)) == "PEAK_MORNING"
    assert infer_traffic_band(datetime(2026, 12, 7, 14, 0)) == "MIDDAY"
    assert infer_traffic_band(datetime(2026, 12, 7, 18, 45)) == "PEAK_EVENING"
    assert infer_traffic_band(datetime(2026, 12, 7, 22, 15)) == "OFF_PEAK"

    off_peak = forecast_eta_drift(10.0, traffic_band="OFF_PEAK", zone_congestion_multiplier=1.0)
    severe = forecast_eta_drift(10.0, traffic_band="SEVERE_CONGESTION", zone_congestion_multiplier=1.2)
    assert severe["projected_eta_minutes"] > off_peak["projected_eta_minutes"]
    assert severe["eta_drift_minutes"] > 0
    assert severe["drift_pct"] > 0

    arrived = forecast_eta_drift(0.02, traffic_band="PEAK_EVENING")
    assert arrived["projected_eta_minutes"] == 0

    low_risk = score_sla_breach_risk(10, 0, sla_target_minutes=40, elapsed_minutes=2.0, route_anomaly_flag=False)
    assert low_risk["sla_risk_level"] in ("LOW", "MEDIUM")
    assert low_risk["breach_predicted"] is False

    crit_risk = score_sla_breach_risk(45, 18, sla_target_minutes=35, elapsed_minutes=10.0, route_anomaly_flag=True)
    assert crit_risk["sla_risk_level"] == "CRITICAL"
    assert crit_risk["breach_predicted"] is True
    assert crit_risk["sla_risk_score"] >= 80.0


def test_route_deviation_anomaly_detector():
    base_time = datetime(2026, 12, 7, 10, 0, 0)
    target_lat, target_lon = 16.5210, 80.6190
    prev_dist = calculate_haversine_km(16.5062, 80.6480, target_lat, target_lon)
    prev_ping = SimpleNamespace(
        latitude=16.5062,
        longitude=80.6480,
        distance_to_target_km=prev_dist,
        recorded_at=base_time,
    )

    # Normal progression toward target
    normal = detect_route_deviation(
        current_lat=16.5125,
        current_lon=80.6350,
        target_lat=target_lat,
        target_lon=target_lon,
        previous_ping=prev_ping,
        speed_kmh=25.0,
        checkin_stage="EN_ROUTE",
        now=base_time + timedelta(minutes=5),
    )
    assert normal["deviation_detected"] is False

    # GPS teleport jump (e.g., 5 km in 10 seconds -> 1800 km/h)
    jump = detect_route_deviation(
        current_lat=16.5500,
        current_lon=80.6900,
        target_lat=target_lat,
        target_lon=target_lon,
        previous_ping=prev_ping,
        speed_kmh=30.0,
        checkin_stage="EN_ROUTE",
        now=base_time + timedelta(seconds=10),
    )
    assert jump["deviation_detected"] is True
    assert "GPS_JUMP_ANOMALY" in jump["anomaly_codes"]
    assert "AWAY_FROM_TARGET_DETOUR" in jump["anomaly_codes"]

    # Prolonged stall (moved 0 m in 20 minutes while > 0.5 km away)
    stall = detect_route_deviation(
        current_lat=16.5062,
        current_lon=80.6480,
        target_lat=target_lat,
        target_lon=target_lon,
        previous_ping=prev_ping,
        speed_kmh=0.0,
        checkin_stage="EN_ROUTE",
        now=base_time + timedelta(minutes=20),
    )
    assert stall["deviation_detected"] is True
    assert "PROLONGED_ROUTE_STALL" in stall["anomaly_codes"]


def test_zone_payload_validator_rejects_bad_inputs():
    valid = validate_zone_create_payload({
        "zone_code": "VJA-BENZ-01",
        "zone_name": "Benz Circle Arterial Hub",
        "city": "Vijayawada",
        "center_lat": 16.5062,
        "center_lon": 80.6480,
        "radius_meters": 600,
        "sla_arrival_minutes": 30,
        "default_traffic_band": "PEAK_MORNING",
        "congestion_multiplier": 1.35,
    })
    assert valid["zone_code"] == "VJA-BENZ-01"
    assert valid["radius_meters"] == 600

    with pytest.raises(FieldTelemetryValidationError):
        validate_zone_create_payload({
            "zone_code": "bad code!",
            "zone_name": "Invalid",
            "center_lat": 16.5062,
            "center_lon": 80.6480,
        })
