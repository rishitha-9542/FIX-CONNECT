"""
API integration, RBAC & workflow tests for Field Telemetry, Geo-Fence Check-In & Safety Checklists
(/api/field-telemetry/*).
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
import backend.domains.field_telemetry.models  # noqa: F401
from backend.domains.field_telemetry.routes import field_telemetry_bp


@pytest.fixture()
def ft_app():
    app = create_app("testing")
    if "field_telemetry" not in app.blueprints:
        app.register_blueprint(field_telemetry_bp)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_users():
    cust = User(
        email="ft.cust@fixconnect.test",
        phone="9091000001",
        password_hash="x",
        role="CUSTOMER",
        status="ACTIVE",
    )
    tech = User(
        email="ft.tech@fixconnect.test",
        phone="9091000002",
        password_hash="x",
        role="TECHNICIAN",
        status="ACTIVE",
    )
    adm = User(
        email="ft.adm@fixconnect.test",
        phone="9091000003",
        password_hash="x",
        role="ADMIN",
        status="ACTIVE",
    )
    db.session.add_all([cust, tech, adm])
    db.session.commit()
    return cust.id, tech.id, adm.id


def test_field_telemetry_rbac_guards(ft_app):
    with ft_app.app_context():
        cust_id, tech_id, adm_id = _seed_users()

    client = ft_app.test_client()

    # Unauthenticated blocked
    assert client.get("/api/field-telemetry/zones").status_code == 401
    assert client.post("/api/field-telemetry/checkin/ping", json={}).status_code == 401

    # Customer & Technician cannot create zones or read ops summary
    assert client.post(
        "/api/field-telemetry/zones",
        headers={"X-User-Id": str(cust_id)},
        json={},
    ).status_code == 403
    assert client.post(
        "/api/field-telemetry/zones",
        headers={"X-User-Id": str(tech_id)},
        json={},
    ).status_code == 403
    assert client.get(
        "/api/field-telemetry/ops/summary",
        headers={"X-User-Id": str(tech_id)},
    ).status_code == 403

    # Customer cannot submit technician pings or safety checklists
    assert client.post(
        "/api/field-telemetry/checkin/ping",
        headers={"X-User-Id": str(cust_id)},
        json={},
    ).status_code == 403
    assert client.post(
        "/api/field-telemetry/safety-checklists",
        headers={"X-User-Id": str(cust_id)},
        json={},
    ).status_code == 403

    # Admin cannot submit technician ping directly
    assert client.post(
        "/api/field-telemetry/checkin/ping",
        headers={"X-User-Id": str(adm_id)},
        json={},
    ).status_code == 403


def test_geofence_zone_crud_and_checkin_eta_flow(ft_app):
    with ft_app.app_context():
        _, tech_id, adm_id = _seed_users()

    client = ft_app.test_client()
    adm_hdr = {"X-User-Id": str(adm_id)}
    tech_hdr = {"X-User-Id": str(tech_id)}

    # Reject out-of-Vijayawada coordinates when city=Vijayawada
    bad_zone = client.post(
        "/api/field-telemetry/zones",
        headers=adm_hdr,
        json={
            "zone_code": "VJA-BAD-01",
            "zone_name": "Invalid London Coords",
            "city": "Vijayawada",
            "center_lat": 51.5074,
            "center_lon": -0.1278,
        },
    )
    assert bad_zone.status_code == 400

    # Create Benz Circle geo-fence zone
    z_resp = client.post(
        "/api/field-telemetry/zones",
        headers=adm_hdr,
        json={
            "zone_code": "VJA-BENZ-01",
            "zone_name": "Benz Circle Commercial Core",
            "city": "Vijayawada",
            "ward_code": "WARD-22",
            "center_lat": 16.5062,
            "center_lon": 80.6480,
            "radius_meters": 600,
            "sla_arrival_minutes": 30,
            "default_traffic_band": "PEAK_MORNING",
            "congestion_multiplier": 1.25,
        },
    )
    assert z_resp.status_code == 201
    zone = z_resp.get_json()["data"]
    zone_id = zone["id"]

    # Duplicate zone_code -> 409
    dup_resp = client.post(
        "/api/field-telemetry/zones",
        headers=adm_hdr,
        json={
            "zone_code": "VJA-BENZ-01",
            "zone_name": "Duplicate Zone",
            "city": "Vijayawada",
            "center_lat": 16.5062,
            "center_lon": 80.6480,
        },
    )
    assert dup_resp.status_code == 409

    # Update & toggle zone
    upd_resp = client.put(
        f"/api/field-telemetry/zones/{zone_id}",
        headers=adm_hdr,
        json={"radius_meters": 750},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.get_json()["data"]["radius_meters"] == 750

    # 1. Ping outside geo-fence (One Town -> target Benz Circle)
    p1 = client.post(
        "/api/field-telemetry/checkin/ping",
        headers=tech_hdr,
        json={
            "booking_id": "BK-FT-901",
            "checkin_stage": "EN_ROUTE",
            "latitude": 16.5210,
            "longitude": 80.6190,
            "target_lat": 16.5062,
            "target_lon": 80.6480,
            "speed_kmh": 24.0,
            "traffic_band": "PEAK_MORNING",
        },
    )
    assert p1.status_code == 201
    d1 = p1.get_json()["data"]
    assert d1["ping"]["checkin_stage"] == "EN_ROUTE"
    assert d1["geofence"]["entered"] is False
    assert d1["eta_forecast"]["traffic_band"] == "PEAK_MORNING"

    # 2. Ping inside Benz Circle geo-fence -> auto-promotes EN_ROUTE to GEOFENCE_ENTERED
    p2 = client.post(
        "/api/field-telemetry/checkin/ping",
        headers=tech_hdr,
        json={
            "booking_id": "BK-FT-901",
            "checkin_stage": "EN_ROUTE",
            "latitude": 16.5068,
            "longitude": 80.6485,
            "target_lat": 16.5062,
            "target_lon": 80.6480,
            "speed_kmh": 18.0,
        },
    )
    assert p2.status_code == 201
    d2 = p2.get_json()["data"]
    assert d2["geofence"]["entered"] is True
    assert d2["geofence"]["auto_promoted_stage"] is True
    assert d2["ping"]["checkin_stage"] == "GEOFENCE_ENTERED"
    assert d2["ping"]["zone_id"] == zone_id

    # 3. Recompute ETA under SEVERE_CONGESTION
    recomp = client.post(
        "/api/field-telemetry/bookings/BK-FT-901/eta-recompute",
        headers=adm_hdr,
        json={"traffic_band": "SEVERE_CONGESTION", "latitude": 16.5120, "longitude": 80.6380},
    )
    assert recomp.status_code == 201
    assert recomp.get_json()["data"]["traffic_band"] == "SEVERE_CONGESTION"

    # 4. Backward stage transition rejected (GEOFENCE_ENTERED -> EN_ROUTE)
    bad_stage = client.post(
        "/api/field-telemetry/checkin/ping",
        headers=tech_hdr,
        json={
            "booking_id": "BK-FT-901",
            "checkin_stage": "EN_ROUTE",
            "latitude": 16.5065,
            "longitude": 80.6482,
            "target_lat": 16.5062,
            "target_lon": 80.6480,
        },
    )
    assert bad_stage.status_code == 409

    # 5. Live booking telemetry & ETA history
    live = client.get("/api/field-telemetry/bookings/BK-FT-901/live", headers=tech_hdr)
    assert live.status_code == 200
    live_data = live.get_json()["data"]
    assert live_data["ping_count"] == 2
    assert live_data["geofence_entered_ever"] is True
    assert len(live_data["eta_forecasts"]) == 3

    hist = client.get("/api/field-telemetry/bookings/BK-FT-901/eta-history", headers=adm_hdr)
    assert hist.status_code == 200
    assert hist.get_json()["data"]["count"] == 3


def test_safety_checklist_submission_audit_and_ops_summary(ft_app):
    with ft_app.app_context():
        _, tech_id, adm_id = _seed_users()

    client = ft_app.test_client()
    adm_hdr = {"X-User-Id": str(adm_id)}
    tech_hdr = {"X-User-Id": str(tech_id)}

    # Seed zone & arrival ping
    client.post(
        "/api/field-telemetry/zones",
        headers=adm_hdr,
        json={
            "zone_code": "VJA-GOV-01",
            "zone_name": "Governorpet Hub",
            "city": "Vijayawada",
            "center_lat": 16.5125,
            "center_lon": 80.6290,
            "radius_meters": 500,
        },
    )
    client.post(
        "/api/field-telemetry/checkin/ping",
        headers=tech_hdr,
        json={
            "booking_id": "BK-SAF-101",
            "checkin_stage": "ON_SITE_ARRIVED",
            "latitude": 16.5126,
            "longitude": 80.6291,
            "target_lat": 16.5125,
            "target_lon": 80.6290,
        },
    )

    # 1. Submit failing safety checklist (OPEN_GROUND + MCB not isolated)
    fail_resp = client.post(
        "/api/field-telemetry/safety-checklists",
        headers=tech_hdr,
        json={
            "booking_id": "BK-SAF-101",
            "appliance_category": "AC",
            "line_voltage_v": 232.0,
            "neutral_earth_voltage_v": 12.0,
            "earthing_status": "OPEN_GROUND",
            "mcb_isolated": False,
            "ppe_insulated_gloves": True,
            "ppe_dielectric_boots": True,
            "leakage_current_ma": 3.0,
            "refrigerant_leak_check_ok": True,
        },
    )
    assert fail_resp.status_code == 201
    fail_data = fail_resp.get_json()["data"]
    assert fail_data["passed"] is False
    assert fail_data["status"] == "FAILED"
    assert fail_data["repair_cleared"] is False

    # Admin cannot APPROVE a failed safety checklist
    bad_audit = client.post(
        f"/api/field-telemetry/safety-checklists/{fail_data['id']}/audit",
        headers=adm_hdr,
        json={"decision": "APPROVED", "audit_notes": "Trying to bypass"},
    )
    assert bad_audit.status_code == 409

    # 2. Remediate & submit passing checklist
    pass_resp = client.post(
        "/api/field-telemetry/safety-checklists",
        headers=tech_hdr,
        json={
            "booking_id": "BK-SAF-101",
            "appliance_category": "AC",
            "line_voltage_v": 230.0,
            "neutral_earth_voltage_v": 1.4,
            "earthing_status": "PROPER",
            "mcb_isolated": True,
            "ppe_insulated_gloves": True,
            "ppe_dielectric_boots": True,
            "leakage_current_ma": 1.8,
            "refrigerant_leak_check_ok": True,
            "technician_notes": "Used isolation transformer & verified earthing",
        },
    )
    assert pass_resp.status_code == 201
    pass_data = pass_resp.get_json()["data"]
    assert pass_data["passed"] is True
    assert pass_data["safety_score_pct"] == 100.0
    assert pass_data["repair_cleared"] is True

    # Admin audits and approves passing checklist
    ok_audit = client.post(
        f"/api/field-telemetry/safety-checklists/{pass_data['id']}/audit",
        headers=adm_hdr,
        json={"decision": "APPROVED", "audit_notes": "Verified multimeter reading"},
    )
    assert ok_audit.status_code == 200
    assert ok_audit.get_json()["data"]["status"] == "AUDITED_APPROVED"

    # Ops summary & technician snapshot
    ops = client.get("/api/field-telemetry/ops/summary", headers=adm_hdr)
    assert ops.status_code == 200
    kpis = ops.get_json()["data"]["kpis"]
    assert kpis["tracked_bookings"] == 1
    assert kpis["geofence_compliance_pct"] == 100.0
    assert kpis["safety_checklists_total"] == 2
    assert kpis["safety_checklists_passed"] == 1
    assert kpis["safety_pass_rate_pct"] == 50.0

    snap = client.get("/api/field-telemetry/technician/my-telemetry", headers=tech_hdr)
    assert snap.status_code == 200
    assert len(snap.get_json()["data"]["recent_pings"]) == 1
    assert len(snap.get_json()["data"]["recent_safety_checklists"]) == 2
