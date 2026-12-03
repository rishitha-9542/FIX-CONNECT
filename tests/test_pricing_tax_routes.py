"""
Integration & RBAC tests for /api/pricing endpoints wiring
PricingCalculatorService, DynamicPricingEngine, and TaxAccountingService.
"""

from datetime import date, datetime

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import (
    Booking,
    Customer,
    Estimate,
    EstimateItem,
    Inspection,
    Technician,
    User,
)
from backend.services.tax_accounting_service import TaxAccountingService


@pytest.fixture()
def app_ctx():
    app = create_app("testing")
    TaxAccountingService.clear_ledger()
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
    TaxAccountingService.clear_ledger()


def _create_user_fixtures():
    cust_user = User(email="cust1@fixconnect.test", phone="9000000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    other_cust_user = User(email="cust2@fixconnect.test", phone="9000000002", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech_user = User(email="tech1@fixconnect.test", phone="9000000003", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    admin_user = User(email="admin1@fixconnect.test", phone="9000000004", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust_user, other_cust_user, tech_user, admin_user])
    db.session.flush()

    cust = Customer(user_id=cust_user.id, name="Ramesh Rao", address="MG Road", area="Benz Circle", city="Vijayawada", pincode="520010")
    other_cust = Customer(user_id=other_cust_user.id, name="Suresh Babu", address="Bandar Road", area="Labbipet", city="Vijayawada", pincode="520010")
    tech = Technician(
        user_id=tech_user.id,
        name="Kiran Kumar",
        experience_years=6,
        base_area="Benz Circle",
        city="Vijayawada",
        latitude=16.5062,
        longitude=80.6480,
        is_verified=True,
        inspection_fee=199.00,
    )
    db.session.add_all([cust, other_cust, tech])
    db.session.flush()
    return cust_user, other_cust_user, tech_user, admin_user, cust, other_cust, tech


def _create_booking(booking_id, cust_id, tech_id, status="COMPLETED", labor=1000.0, parts=500.0, deferred=False):
    booking = Booking(
        id=booking_id,
        customer_id=cust_id,
        technician_id=tech_id,
        device_category="AIR_CONDITIONER",
        device_brand="LG",
        device_model="Dual Inverter 1.5T",
        problem_description="Cooling low",
        booking_date=date.today(),
        time_slot="MORNING",
        customer_address="MG Road",
        customer_area="Benz Circle",
        customer_pincode="520010",
        customer_lat=16.5062,
        customer_lon=80.6480,
        booking_fee=0.00,
        status=status,
    )
    db.session.add(booking)
    db.session.flush()

    insp = Inspection(
        booking_id=booking.id,
        technician_id=tech_id,
        diagnosed_problem="Low cooling output and compressor trip",
        root_cause="Weak run capacitor and choked indoor coil",
        inspection_fee=199.00,
        inspection_date=datetime.utcnow(),
        status="COMPLETED",
    )
    db.session.add(insp)
    db.session.flush()

    decision = "DEFERRED" if deferred else "APPROVED"
    est = Estimate(
        booking_id=booking.id,
        inspection_id=insp.id,
        parts_cost=parts,
        labor_cost=labor,
        inspection_fee=199.00,
        total_amount=199.00 if deferred else round(labor + parts, 2),
        decision=decision,
    )
    db.session.add(est)
    db.session.flush()

    if not deferred:
        db.session.add(EstimateItem(
            estimate_id=est.id,
            item_type="PART",
            description="Dual Capacitor 45uF",
            quantity=1,
            unit_price=parts,
            total_price=parts,
        ))
        db.session.add(EstimateItem(
            estimate_id=est.id,
            item_type="LABOR",
            description="AC Capacitor Replacement & Testing",
            quantity=1,
            unit_price=labor,
            total_price=labor,
        ))

    db.session.commit()
    return booking


def test_rate_cards_listing_and_filtering(app_ctx):
    client = app_ctx.test_client()

    res = client.get("/api/pricing/rate-cards")
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert data["sac_code"] == "998717"
    assert "AIR_CONDITIONER" in data["rate_cards"]
    assert data["total_services"] >= 20
    assert data["refrigerant_per_gram"]["R32"] == 1.20

    res_cat = client.get("/api/pricing/rate-cards?category=RO_PURIFIER&q=membrane")
    assert res_cat.status_code == 200
    ro_items = res_cat.get_json()["data"]["rate_cards"]["RO_PURIFIER"]
    assert len(ro_items) == 1
    assert ro_items[0]["code"] == "RO_MEMBRANE_FIT" or ro_items[0]["code"] == "RO_MEMBRANE_INSTALL"

    bad = client.get("/api/pricing/rate-cards?category=NONEXISTENT")
    assert bad.status_code == 400


def test_instant_quote_multi_task_surge_night_and_warranty_zeroing(app_ctx):
    client = app_ctx.test_client()

    # Standard multi-task quote + refrigerant + night surcharge (22:00) + May seasonal surge
    res = client.post("/api/pricing/quote", json={
        "appliance_type": "AIR_CONDITIONER",
        "tasks": ["ROUTINE_WASH_SERVICE", "REFRIGERANT_RECHARGE"],
        "refrigerant_type": "R32",
        "refrigerant_grams": 100,
        "parts_cost": 200.0,
        "booking_hour": 22,
        "apply_dynamic_surge": True,
        "active_bookings_in_ward": 9,
        "available_technicians_in_ward": 2,
        "target_date": "2026-05-15T10:00:00",
    })
    assert res.status_code == 200
    quote = res.get_json()["data"]
    b = quote["breakdown"]
    assert b["base_labor_charges"] == 1699.0  # 499 + 1200
    assert quote["surge_details"]["surge_multiplier"] == 1.35  # Capped at 1.35x
    assert b["night_emergency_surge"] == 200.0
    assert b["refrigerant_gas_cost"] == 120.0
    assert b["total_gst_18_percent"] == round(b["cgst_9_percent"] + b["sgst_9_percent"], 2)
    assert b["grand_total"] == round(b["subtotal_taxable"] + b["total_gst_18_percent"], 2)

    # 30-day warranty revisit strictly zeroes labor, dynamic surge, and night surcharge
    res_warranty = client.post("/api/pricing/quote", json={
        "appliance_type": "AIR_CONDITIONER",
        "tasks": ["ROUTINE_WASH_SERVICE", "REFRIGERANT_RECHARGE"],
        "booking_hour": 22,
        "apply_dynamic_surge": True,
        "is_warranty_revisit": True,
    })
    assert res_warranty.status_code == 200
    wb = res_warranty.get_json()["data"]["breakdown"]
    assert wb["labor_charges"] == 0.0
    assert wb["dynamic_surge_amount"] == 0.0
    assert wb["night_emergency_surge"] == 0.0
    assert wb["grand_total"] == 0.0

    # Validation error checks
    assert client.post("/api/pricing/quote", json={"parts_cost": -10}).status_code == 400
    assert client.post("/api/pricing/quote", json={"booking_hour": 29}).status_code == 400


def test_gst_invoice_authz_and_deferred_vs_completed(app_ctx):
    with app_ctx.app_context():
        cust_user, other_cust_user, tech_user, admin_user, cust, _, tech = _create_user_fixtures()
        _create_booking("BK-PR4-01", cust.id, tech.id, status="COMPLETED", labor=1200.0, parts=800.0, deferred=False)
        _create_booking("BK-PR4-02", cust.id, tech.id, status="CUSTOMER_DEFERRED", labor=0.0, parts=0.0, deferred=True)
        cust_uid = cust_user.id
        other_uid = other_cust_user.id
        tech_uid = tech_user.id
        admin_uid = admin_user.id

    client = app_ctx.test_client()

    # Unauthenticated blocked
    assert client.get("/api/pricing/gst-invoice/BK-PR4-01").status_code == 401
    # Unauthorized third-party customer blocked (IDOR check)
    assert client.get("/api/pricing/gst-invoice/BK-PR4-01", headers={"X-User-Id": str(other_uid)}).status_code == 403
    # Non-existent booking
    assert client.get("/api/pricing/gst-invoice/BK-MISSING", headers={"X-User-Id": str(admin_uid)}).status_code == 404

    # Booking customer accesses intra-state AP invoice with Rs 199 inspection credit
    res_cust = client.get("/api/pricing/gst-invoice/BK-PR4-01", headers={"X-User-Id": str(cust_uid)})
    assert res_cust.status_code == 200
    inv = res_cust.get_json()["data"]
    assert inv["sac_code"] == "998717"
    assert inv["tax_breakdown"]["is_deferred"] is False
    assert inv["tax_breakdown"]["inspection_fee_credit_applied"] == 199.0
    assert inv["tax_breakdown"]["grand_total"] == 1801.0  # (1200 + 800) - 199 credit
    assert inv["tax_breakdown"]["is_intra_state"] is True
    assert inv["tax_breakdown"]["cgst_rate"] == 9.0
    assert len(inv["items"]) == 2

    # Inter-state IGST calculation for assigned technician
    res_tech = client.get("/api/pricing/gst-invoice/BK-PR4-01?state_code=36", headers={"X-User-Id": str(tech_uid)})
    assert res_tech.status_code == 200
    igst_tb = res_tech.get_json()["data"]["tax_breakdown"]
    assert igst_tb["is_intra_state"] is False
    assert igst_tb["igst_rate"] == 18.0
    assert igst_tb["cgst_amount"] == 0.0

    # Deferred inspection-only invoice (Rs 199 inclusive of GST)
    res_def = client.get("/api/pricing/gst-invoice/BK-PR4-02", headers={"X-User-Id": str(cust_uid)})
    assert res_def.status_code == 200
    def_inv = res_def.get_json()["data"]
    assert def_inv["tax_breakdown"]["is_deferred"] is True
    assert def_inv["tax_breakdown"]["grand_total"] == 199.0
    assert def_inv["warranty_eligible"] is False


def test_admin_gstr1_trial_balance_and_idempotent_settlement(app_ctx):
    with app_ctx.app_context():
        cust_user, _, _, admin_user, cust, _, tech = _create_user_fixtures()
        _create_booking("BK-PR4-LED-1", cust.id, tech.id, status="COMPLETED", labor=1000.0, parts=500.0, deferred=False)
        cust_uid = cust_user.id
        admin_uid = admin_user.id

    client = app_ctx.test_client()

    # Non-admin blocked from accounting reports & settle endpoint
    assert client.get("/api/pricing/gstr1-summary", headers={"X-User-Id": str(cust_uid)}).status_code == 403
    assert client.get("/api/pricing/ledger-trial-balance", headers={"X-User-Id": str(cust_uid)}).status_code == 403
    assert client.post("/api/pricing/gst-invoice/BK-PR4-LED-1/settle", headers={"X-User-Id": str(cust_uid)}).status_code == 403

    # First settle creates balanced journal entry
    settle_1 = client.post("/api/pricing/gst-invoice/BK-PR4-LED-1/settle", headers={"X-User-Id": str(admin_uid)})
    assert settle_1.status_code == 201
    s1_data = settle_1.get_json()["data"]
    assert s1_data["created"] is True
    assert s1_data["is_balanced"] is True

    # Second settle is idempotent (does not duplicate journal entry)
    settle_2 = client.post("/api/pricing/gst-invoice/BK-PR4-LED-1/settle", headers={"X-User-Id": str(admin_uid)})
    assert settle_2.status_code == 200
    assert settle_2.get_json()["data"]["created"] is False

    # GSTR-1 without re-sync reflects the 1 settled invoice; trial balance stays balanced even after full DB sync
    gstr1_single = client.get("/api/pricing/gstr1-summary?month=12&year=2026&sync=false", headers={"X-User-Id": str(admin_uid)})
    assert gstr1_single.status_code == 200
    assert gstr1_single.get_json()["data"]["b2c_small_supplies"]["total_invoices_count"] == 1

    # Trial balance & full GSTR-1 sync across all settled DB bookings (including deferred) remain balanced
    tb_res = client.get("/api/pricing/ledger-trial-balance?sync=true", headers={"X-User-Id": str(admin_uid)})
    assert tb_res.status_code == 200
    assert tb_res.get_json()["data"]["is_balanced"] is True

    gstr1_res = client.get("/api/pricing/gstr1-summary?month=12&year=2026&sync=true", headers={"X-User-Id": str(admin_uid)})
    assert gstr1_res.status_code == 200
    gstr1 = gstr1_res.get_json()["data"]
    assert gstr1["gstin"] == TaxAccountingService.PLATFORM_GSTIN
    assert gstr1["b2c_small_supplies"]["total_invoices_count"] >= 1
    assert gstr1["b2c_small_supplies"]["total_tax_collected"] > 0
