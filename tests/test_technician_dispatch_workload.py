"""
Integration & Safety Policy tests for Technician Availability, Workload Fatigue,
2-Opt Route Optimization, Fair Dispatch Evaluation, and Fleet Overview endpoints.
"""

from datetime import date, timedelta

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import Booking, Customer, Technician, User


@pytest.fixture()
def dispatch_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_dispatch_actors():
    cust_u = User(email="dsp.cust@fixconnect.test", phone="9555555501", password_hash="x", role="CUSTOMER", status="ACTIVE")
    t1_u = User(email="dsp.t1@fixconnect.test", phone="9555555502", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    t2_u = User(email="dsp.t2@fixconnect.test", phone="9555555503", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    admin_u = User(email="dsp.admin@fixconnect.test", phone="9555555504", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust_u, t1_u, t2_u, admin_u])
    db.session.flush()

    cust = Customer(user_id=cust_u.id, name="Meera Nair", address="Benz Circle", area="Benz Circle", city="Vijayawada", pincode="520010")
    t1 = Technician(user_id=t1_u.id, name="Ramesh Fresh", experience_years=6, base_area="Benz Circle", city="Vijayawada", latitude=16.5062, longitude=80.6480, is_verified=True, availability="AVAILABLE")
    t2 = Technician(user_id=t2_u.id, name="Suresh Busy", experience_years=9, base_area="Governorpet", city="Vijayawada", latitude=16.5186, longitude=80.6200, is_verified=True, availability="AVAILABLE")
    db.session.add_all([cust, t1, t2])
    db.session.flush()

    b_main = Booking(
        id="BK-DSP-101",
        customer_id=cust.id,
        technician_id=t2.id,
        device_category="AIR_CONDITIONER_OUTDOOR_UNIT",
        problem_description="Outdoor compressor trip",
        booking_date=date.today(),
        time_slot="MORNING",
        customer_address="MG Road",
        customer_area="Benz Circle",
        customer_pincode="520010",
        customer_lat=16.5062,
        customer_lon=80.6480,
        booking_fee=0.0,
        status="BOOKED",
    )
    db.session.add(b_main)

    # Load Technician 2 with 6 heavy jobs today so fatigue enters EXHAUSTED dispatch lockout
    for idx in range(5):
        db.session.add(Booking(
            id=f"BK-DSP-FAT-{idx}",
            customer_id=cust.id,
            technician_id=t2.id,
            device_category="AIR_CONDITIONER_OUTDOOR_UNIT",
            problem_description="Heavy rooftop unit",
            booking_date=date.today(),
            time_slot="AFTERNOON",
            customer_address="Patamata",
            customer_area="Patamata",
            customer_pincode="520010",
            customer_lat=16.5010,
            customer_lon=80.6620,
            booking_fee=0.0,
            status="ACCEPTED",
        ))
    db.session.commit()
    return cust_u.id, t1_u.id, t1.id, t2_u.id, t2.id, admin_u.id


def test_technician_availability_workload_and_route_plan(dispatch_app):
    with dispatch_app.app_context():
        cust_uid, t1_uid, t1_id, t2_uid, t2_id, admin_uid = _seed_dispatch_actors()

    client = dispatch_app.test_client()

    # Non-technician blocked
    assert client.put("/api/technician/availability", json={"availability": "BUSY"}, headers={"X-User-Id": str(cust_uid)}).status_code == 403

    # Update technician availability & shift telemetry persisted in TechnicianShiftLog
    av = client.put(
        "/api/technician/availability",
        headers={"X-User-Id": str(t1_uid)},
        json={
            "availability": "BUSY",
            "vehicle_info": "Honda Activa 6G (AP 16 ZX 1100)",
            "odometer_km_today": 18.4,
            "current_lat": 16.5070,
            "current_lon": 80.6490,
            "shift_note": "At Auto Nagar parts pickup",
        },
    )
    assert av.status_code == 200
    assert av.get_json()["data"]["technician"]["availability"] == "BUSY"
    assert av.get_json()["data"]["shift"]["fuel_allowance_inr"] == round(18.4 * 3.50, 2)

    # Restore AVAILABLE
    assert client.put(
        "/api/technician/availability",
        headers={"X-User-Id": str(t1_uid)},
        json={"availability": "AVAILABLE"},
    ).status_code == 200

    # Workload & fatigue calculation on real ORM models (no AttributeError)
    wl1 = client.get("/api/technician/workload", headers={"X-User-Id": str(t1_uid)}).get_json()["data"]
    assert wl1["name"] == "Ramesh Fresh"
    assert wl1["dispatch_allowed"] is True
    assert wl1["fatigue_level"] == "FRESH"

    wl2 = client.get("/api/technician/workload", headers={"X-User-Id": str(t2_uid)}).get_json()["data"]
    assert wl2["jobs_assigned_today"] == 6
    assert wl2["fatigue_level"] == "EXHAUSTED"
    assert wl2["dispatch_allowed"] is False

    # Multi-stop 2-opt route planning for Technician 2
    rp = client.get("/api/technician/route-plan?departure_hour=9.5", headers={"X-User-Id": str(t2_uid)})
    assert rp.status_code == 200
    assert len(rp.get_json()["data"]["ordered_jobs"]) == 6
    assert rp.get_json()["data"]["total_distance_km"] > 0


def test_fair_dispatch_safety_lockout_and_fleet_overview(dispatch_app):
    with dispatch_app.app_context():
        cust_uid, _, t1_id, _, t2_id, admin_uid = _seed_dispatch_actors()

    client = dispatch_app.test_client()

    # Fair dispatch evaluation skips EXHAUSTED Technician 2 and recommends Technician 1
    ev = client.post(
        "/api/technicians/dispatch/evaluate",
        headers={"X-User-Id": str(admin_uid)},
        json={"device_category": "AIR_CONDITIONER_OUTDOOR_UNIT", "lat": 16.5062, "lon": 80.6480},
    )
    assert ev.status_code == 200
    ranked_ids = [c["technician_id"] for c in ev.get_json()["data"]["candidates"]]
    assert t1_id in ranked_ids
    assert t2_id not in ranked_ids

    # Admin attempting to assign EXHAUSTED Technician 2 without force receives 409 safety block
    blk = client.post(
        "/api/technicians/dispatch/assign",
        headers={"X-User-Id": str(admin_uid)},
        json={"booking_id": "BK-DSP-101", "technician_id": t2_id},
    )
    assert blk.status_code == 409

    # Admin assigns eligible Technician 1 -> persisted in Booking + DispatchAssignmentLog
    ok_assign = client.post(
        "/api/technicians/dispatch/assign",
        headers={"X-User-Id": str(admin_uid)},
        json={"booking_id": "BK-DSP-101", "technician_id": t1_id, "notes": "Balanced workload"},
    )
    assert ok_assign.status_code == 200
    assert ok_assign.get_json()["data"]["technician_id"] == t1_id

    # Fleet overview admin-only check
    assert client.get("/api/technicians/fleet/overview", headers={"X-User-Id": str(cust_uid)}).status_code == 403
    fl = client.get("/api/technicians/fleet/overview", headers={"X-User-Id": str(admin_uid)})
    assert fl.status_code == 200
    fl_data = fl.get_json()["data"]
    assert fl_data["active_units_count"] >= 2
    assert fl_data["total_fuel_allowance_inr"] > 0
