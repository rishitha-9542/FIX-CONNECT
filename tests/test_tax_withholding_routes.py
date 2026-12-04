"""
Integration, DB Persistence, RBAC & Reconciliation Tests for Section 194C / 206AA
Tax Withholding, Form 16A, and Form 26Q endpoints (/api/tax-withholding/...).
"""

from datetime import date, datetime

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import Booking, Customer, Estimate, Inspection, Technician, User
from backend.services.technician_tax_withholding_service import tax_withholding_service


@pytest.fixture()
def tax_app():
    app = create_app("testing")
    tax_withholding_service.contractor_profiles.clear()
    tax_withholding_service.withholding_ledger.clear()
    tax_withholding_service._seed_sample_technicians()
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
    tax_withholding_service.contractor_profiles.clear()
    tax_withholding_service.withholding_ledger.clear()
    tax_withholding_service._seed_sample_technicians()


def _seed_tax_actors():
    cust_u = User(email="tax.cust@fixconnect.test", phone="9333333301", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech_u = User(email="tax.tech@fixconnect.test", phone="9333333302", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    other_tech_u = User(email="tax.othertech@fixconnect.test", phone="9333333303", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    admin_u = User(email="tax.admin@fixconnect.test", phone="9333333304", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust_u, tech_u, other_tech_u, admin_u])
    db.session.flush()

    cust = Customer(user_id=cust_u.id, name="Anil Kumar", address="Benz Circle", area="Benz Circle", city="Vijayawada", pincode="520010")
    tech = Technician(user_id=tech_u.id, name="Raju Technician", experience_years=5, base_area="Governorpet", city="Vijayawada", latitude=16.51, longitude=80.62, is_verified=True)
    other_tech = Technician(user_id=other_tech_u.id, name="Vijay Technician", experience_years=4, base_area="One Town", city="Vijayawada", latitude=16.52, longitude=80.61, is_verified=True)
    db.session.add_all([cust, tech, other_tech])
    db.session.flush()

    booking = Booking(
        id="BK-TAX-701",
        customer_id=cust.id,
        technician_id=tech.id,
        device_category="WASHING_MACHINE",
        problem_description="Drum bearing noise",
        booking_date=date.today(),
        time_slot="AFTERNOON",
        customer_address="MG Road",
        customer_area="Benz Circle",
        customer_pincode="520010",
        customer_lat=16.51,
        customer_lon=80.62,
        booking_fee=0.0,
        status="COMPLETED",
    )
    db.session.add(booking)
    db.session.flush()

    insp = Inspection(
        booking_id=booking.id,
        technician_id=tech.id,
        diagnosed_problem="Damaged drum bearing",
        root_cause="Seal wear",
        inspection_fee=199.00,
        inspection_date=datetime.utcnow(),
        status="COMPLETED",
    )
    db.session.add(insp)
    db.session.flush()

    est = Estimate(
        booking_id=booking.id,
        inspection_id=insp.id,
        parts_cost=1200.0,
        labor_cost=35000.0,
        inspection_fee=199.0,
        total_amount=36200.0,
        decision="APPROVED",
    )
    db.session.add(est)
    db.session.commit()
    return cust_u.id, tech_u.id, tech.id, other_tech_u.id, admin_u.id


def test_tax_withholding_profiles_simulation_deduction_and_form16a_rbac(tax_app):
    with tax_app.app_context():
        cust_uid, tech_uid, tech_id, other_tech_uid, admin_uid = _seed_tax_actors()

    client = tax_app.test_client()

    # Non-admins blocked from admin endpoints
    assert client.get("/api/tax-withholding/profiles").status_code == 401
    assert client.get("/api/tax-withholding/profiles", headers={"X-User-Id": str(cust_uid)}).status_code == 403
    assert client.post("/api/tax-withholding/simulate", json={}, headers={"X-User-Id": str(tech_uid)}).status_code == 403

    # Admin lists initial synced profiles
    list_res = client.get("/api/tax-withholding/profiles", headers={"X-User-Id": str(admin_uid)})
    assert list_res.status_code == 200
    assert list_res.get_json()["data"]["total_contractors"] >= 3

    # Register PAN profile for seeded technician in SQLite
    reg = client.post(
        "/api/tax-withholding/profiles",
        headers={"X-User-Id": str(admin_uid)},
        json={
            "technician_id": tech_id,
            "full_name": "Raju Technician",
            "pan_number": "ABCPR4321D",
            "entity_type": "INDIVIDUAL",
            "strict_pan": True,
        },
    )
    assert reg.status_code == 201
    assert reg.get_json()["data"]["is_pan_verified"] is True

    # Invalid strict PAN rejected
    assert client.post(
        "/api/tax-withholding/profiles",
        headers={"X-User-Id": str(admin_uid)},
        json={"technician_id": 888, "full_name": "Bad", "pan_number": "BADPAN", "strict_pan": True},
    ).status_code == 400

    # Simulate single contract >= 30,000 triggers 1% Section 194C rate
    sim = client.post(
        "/api/tax-withholding/simulate",
        headers={"X-User-Id": str(admin_uid)},
        json={"technician_id": tech_id, "gross_amount": 32000.0},
    )
    assert sim.status_code == 200
    assert sim.get_json()["data"]["applicable_tds_rate_pct"] == 1.0
    assert sim.get_json()["data"]["tds_amount_deducted"] == 320.0

    # Post immutable deduction & verify DB persistence after clearing memory cache
    ded = client.post(
        "/api/tax-withholding/deduct",
        headers={"X-User-Id": str(admin_uid)},
        json={"technician_id": tech_id, "booking_id": "BK-TAX-MANUAL-1", "gross_amount": 32000.0},
    )
    assert ded.status_code == 201
    assert ded.get_json()["data"]["tds_amount_deducted"] == 320.0

    # Duplicate deduction for same booking+technician blocked
    dup = client.post(
        "/api/tax-withholding/deduct",
        headers={"X-User-Id": str(admin_uid)},
        json={"technician_id": tech_id, "booking_id": "BK-TAX-MANUAL-1", "gross_amount": 32000.0},
    )
    assert dup.status_code == 409

    # Clear in-memory cache; owning technician still reads persisted Form 16A / summary, third party blocked
    tax_withholding_service.contractor_profiles.clear()
    tax_withholding_service.withholding_ledger.clear()

    assert client.get(f"/api/tax-withholding/technicians/{tech_id}/form16a?quarter=Q3", headers={"X-User-Id": str(other_tech_uid)}).status_code == 403
    f16_res = client.get(f"/api/tax-withholding/technicians/{tech_id}/form16a?quarter=Q3", headers={"X-User-Id": str(tech_uid)})
    assert f16_res.status_code == 200
    cert = f16_res.get_json()["data"]
    assert cert["deductee_pan"] == "ABCPR4321D"
    assert cert["total_tax_deducted"] == 320.0


def test_booking_tds_reconciliation_and_form26q_challan_deposit(tax_app):
    with tax_app.app_context():
        _, _, tech_id, _, admin_uid = _seed_tax_actors()

    client = tax_app.test_client()
    client.post(
        "/api/tax-withholding/profiles",
        headers={"X-User-Id": str(admin_uid)},
        json={"technician_id": tech_id, "full_name": "Raju Technician", "pan_number": "ABCPR4321D", "entity_type": "INDIVIDUAL"},
    )

    # First reconciliation creates TDS entry for BK-TAX-701 (labor=35000 >= 30000 -> 1% = 350.0)
    rec_1 = client.post("/api/tax-withholding/reconcile", headers={"X-User-Id": str(admin_uid)})
    assert rec_1.status_code == 200
    r1 = rec_1.get_json()["data"]
    matched = [e for e in r1["reconciled_entries"] if e["booking_id"] == "BK-TAX-701"]
    assert len(matched) == 1
    assert matched[0]["tds_amount_deducted"] == 350.0

    # Second reconciliation skips already-reconciled bookings idempotently
    rec_2 = client.post("/api/tax-withholding/reconcile", headers={"X-User-Id": str(admin_uid)})
    assert rec_2.status_code == 200
    assert rec_2.get_json()["data"]["reconciled_count"] == 0

    # Form 26Q shows pending challan deposit, then Admin deposits challan
    f26_before = client.get("/api/tax-withholding/form26q", headers={"X-User-Id": str(admin_uid)}).get_json()["data"]
    assert f26_before["pending_challan_deposit_inr"] >= 350.0

    dep = client.post(
        "/api/tax-withholding/form26q/deposit",
        headers={"X-User-Id": str(admin_uid)},
        json={"bsr_code": "0510002", "challan_serial_no": "CHL-2026-009"},
    )
    assert dep.status_code == 200
    assert dep.get_json()["data"]["updated_entries"] >= 1

    f26_after = client.get("/api/tax-withholding/form26q", headers={"X-User-Id": str(admin_uid)}).get_json()["data"]
    assert f26_after["pending_challan_deposit_inr"] == 0.0
