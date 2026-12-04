"""
Integration & Persistence tests for Booking Lifecycle (Create/Reschedule/Cancel/Timeline)
and Smart Scheduler DB-backed Slot Reservations & Route Agenda (/api/bookings & /api/scheduler).
"""

from datetime import date, timedelta

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import Customer, Technician, User
from backend.services.scheduler_service import SchedulerService


@pytest.fixture()
def booking_app():
    app = create_app("testing")
    SchedulerService._schedule.clear()
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
    SchedulerService._schedule.clear()


def _seed_booking_actors():
    cust1_u = User(email="bk.cust1@fixconnect.test", phone="9444444401", password_hash="x", role="CUSTOMER", status="ACTIVE")
    cust2_u = User(email="bk.cust2@fixconnect.test", phone="9444444402", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech1_u = User(email="bk.tech1@fixconnect.test", phone="9444444403", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    admin_u = User(email="bk.admin@fixconnect.test", phone="9444444404", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust1_u, cust2_u, tech1_u, admin_u])
    db.session.flush()

    c1 = Customer(user_id=cust1_u.id, name="Priya Sharma", address=" Benz Circle", area="Benz Circle", city="Vijayawada", pincode="520010")
    c2 = Customer(user_id=cust2_u.id, name="Ravi Varma", address="Patamata", area="Patamata", city="Vijayawada", pincode="520010")
    t1 = Technician(user_id=tech1_u.id, name="Srinivas Rao", experience_years=7, base_area="Governorpet", city="Vijayawada", latitude=16.5186, longitude=80.6200, is_verified=True)
    db.session.add_all([c1, c2, t1])
    db.session.commit()
    return cust1_u.id, cust2_u.id, tech1_u.id, t1.id, admin_u.id


def test_booking_reserves_persisted_slot_and_reschedule_cancel_lifecycle(booking_app):
    with booking_app.app_context():
        c1_uid, c2_uid, t1_uid, t1_id, admin_uid = _seed_booking_actors()

    client = booking_app.test_client()
    day_one = (date.today() + timedelta(days=2)).isoformat()
    day_two = (date.today() + timedelta(days=4)).isoformat()

    # Create booking on day_one MORNING (Rs 0 fee) -> persists SlotReservation
    cr = client.post(
        "/api/bookings",
        headers={"X-User-Id": str(c1_uid)},
        json={
            "technician_id": t1_id,
            "device_category": "AIR_CONDITIONER",
            "problem_description": "Outdoor fan not spinning",
            "booking_date": day_one,
            "time_slot": "MORNING",
            "address": "12 MG Road, Benz Circle",
            "area": "Benz Circle",
            "pincode": "520010",
        },
    )
    assert cr.status_code == 201
    booking = cr.get_json()["data"]
    booking_id = booking["id"]
    assert booking["booking_fee"] == 0.0

    # Simulate memory clear: persisted SQLite SlotReservation still marks SLOT_09_11 taken
    SchedulerService._schedule.clear()
    slots_day1 = client.get(f"/api/scheduler/slots?technician_id={t1_id}&date={day_one}&locality=Patamata").get_json()["data"]
    morning_slot = next(s for s in slots_day1 if s["slot_id"] == "SLOT_09_11")
    assert morning_slot["is_available"] is False
    assert morning_slot["booked_by_booking_id"] == booking_id

    # Third-party customer cannot reschedule or read timeline (IDOR)
    assert client.post(
        f"/api/bookings/{booking_id}/reschedule",
        headers={"X-User-Id": str(c2_uid)},
        json={"booking_date": day_two, "time_slot": "EVENING"},
    ).status_code == 403
    assert client.get(f"/api/bookings/{booking_id}/timeline", headers={"X-User-Id": str(c2_uid)}).status_code == 403

    # Past date rejected on reschedule
    past_res = client.post(
        f"/api/bookings/{booking_id}/reschedule",
        headers={"X-User-Id": str(c1_uid)},
        json={"booking_date": "2020-01-01", "time_slot": "AFTERNOON"},
    )
    assert past_res.status_code == 400

    # Reschedule from day_one MORNING to day_two EVENING transfers SlotReservation cleanly
    rsc = client.post(
        f"/api/bookings/{booking_id}/reschedule",
        headers={"X-User-Id": str(c1_uid)},
        json={"booking_date": day_two, "time_slot": "SLOT_17_19", "reason": "Customer requested evening visit"},
    )
    assert rsc.status_code == 200
    assert rsc.get_json()["data"]["booking_date"] == day_two
    assert rsc.get_json()["data"]["time_slot"] == "EVENING"

    # day_one MORNING is now freed!
    slots_day1_after = client.get(f"/api/scheduler/slots?technician_id={t1_id}&date={day_one}").get_json()["data"]
    assert next(s for s in slots_day1_after if s["slot_id"] == "SLOT_09_11")["is_available"] is True

    # Timeline captures booking + reschedule events
    tl = client.get(f"/api/bookings/{booking_id}/timeline", headers={"X-User-Id": str(c1_uid)}).get_json()["data"]
    assert len(tl["events"]) >= 2
    assert "Rescheduled" in tl["events"][-1]["notes"]

    # Agenda for day_two shows 1 stop for technician, blocked for customer
    assert client.get(f"/api/scheduler/agenda?date={day_two}", headers={"X-User-Id": str(c1_uid)}).status_code == 403
    ag = client.get(f"/api/scheduler/agenda?date={day_two}", headers={"X-User-Id": str(t1_uid)})
    assert ag.status_code == 200
    assert ag.get_json()["data"]["total_booked_slots"] == 1

    # Cancel booking releases day_two EVENING slot so c2 can book it immediately
    can = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"X-User-Id": str(c1_uid)},
        json={"reason": "Plan changed"},
    )
    assert can.status_code == 200
    assert can.get_json()["data"]["status"] == "CANCELLED"

    cr2 = client.post(
        "/api/bookings",
        headers={"X-User-Id": str(c2_uid)},
        json={
            "technician_id": t1_id,
            "device_category": "REFRIGERATOR",
            "problem_description": "Defrost issue",
            "booking_date": day_two,
            "time_slot": "EVENING",
            "address": "45 Bandar Road, Patamata",
            "area": "Patamata",
            "pincode": "520010",
        },
    )
    assert cr2.status_code == 201

    # Admin can release an explicit slot via /api/scheduler/release too
    assert client.post(
        "/api/scheduler/release",
        headers={"X-User-Id": str(admin_uid)},
        json={"technician_id": t1_id, "date": day_two, "time_slot": "EVENING"},
    ).status_code == 200
