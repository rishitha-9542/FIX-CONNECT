"""
Integration, DB Persistence, Security & Accounting Tests for Multi-Party Escrow
Vaults & Double-Entry Ledger (/api/payments/escrow/...).
"""

from datetime import date

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import Booking, Customer, Technician, User
from backend.services.escrow_payment_gateway_service import escrow_payment_gateway_service
from backend.services.escrow_accounting_ledger import escrow_accounting_ledger


@pytest.fixture()
def escrow_app():
    app = create_app("testing")
    escrow_payment_gateway_service.escrow_vaults.clear()
    escrow_payment_gateway_service.transaction_ledger.clear()
    escrow_accounting_ledger._journal_entries.clear()
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
    escrow_payment_gateway_service.escrow_vaults.clear()
    escrow_payment_gateway_service.transaction_ledger.clear()
    escrow_accounting_ledger._journal_entries.clear()


def _seed_booking():
    cust_u = User(email="esc.cust@fixconnect.test", phone="9222222201", password_hash="x", role="CUSTOMER", status="ACTIVE")
    other_u = User(email="esc.other@fixconnect.test", phone="9222222202", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech_u = User(email="esc.tech@fixconnect.test", phone="9222222203", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    admin_u = User(email="esc.admin@fixconnect.test", phone="9222222204", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust_u, other_u, tech_u, admin_u])
    db.session.flush()

    cust = Customer(user_id=cust_u.id, name="Lakshmi Narayana", address="Benz Circle", area="Benz Circle", city="Vijayawada", pincode="520010")
    other = Customer(user_id=other_u.id, name="Other User", address="Labbipet", area="Labbipet", city="Vijayawada", pincode="520010")
    tech = Technician(user_id=tech_u.id, name="Venkat Rao", experience_years=8, base_area="Governorpet", city="Vijayawada", latitude=16.5062, longitude=80.6480, is_verified=True)
    db.session.add_all([cust, other, tech])
    db.session.flush()

    booking = Booking(
        id="BK-ESC-901",
        customer_id=cust.id,
        technician_id=tech.id,
        device_category="AIR_CONDITIONER",
        problem_description="Split AC cooling issue",
        booking_date=date.today(),
        time_slot="MORNING",
        customer_address="MG Road",
        customer_area="Benz Circle",
        customer_pincode="520010",
        customer_lat=16.5062,
        customer_lon=80.6480,
        booking_fee=0.0,
        status="REPAIR_IN_PROGRESS",
    )
    db.session.add(booking)
    db.session.commit()
    return cust_u.id, other_u.id, tech_u.id, admin_u.id


def test_escrow_deposit_otp_verification_dispute_hold_and_ledger_balance(escrow_app):
    with escrow_app.app_context():
        cust_uid, other_uid, tech_uid, admin_uid = _seed_booking()

    client = escrow_app.test_client()

    # Unauthenticated & unauthorized BOLA check
    assert client.post("/api/payments/escrow/initiate", json={"booking_id": "BK-ESC-901", "gross_amount": 1180.0}).status_code == 401
    assert client.post(
        "/api/payments/escrow/initiate",
        headers={"X-User-Id": str(other_uid)},
        json={"booking_id": "BK-ESC-901", "gross_amount": 1180.0},
    ).status_code == 403

    # Customer initiates escrow lock -> returns random 4-digit OTP (hashed in DB)
    init_res = client.post(
        "/api/payments/escrow/initiate",
        headers={"X-User-Id": str(cust_uid)},
        json={"booking_id": "BK-ESC-901", "gross_amount": 1180.0, "payment_method": "UPI_SIMULATION"},
    )
    assert init_res.status_code == 201
    vault_data = init_res.get_json()["data"]
    issued_otp = vault_data["handshake_otp_issued"]
    assert len(issued_otp) == 4 and issued_otp.isdigit()
    assert vault_data["escrow_status"] == "FUNDS_LOCKED"
    assert vault_data["technician_net_payable"] == 841.5

    # Simulate process restart: wipe in-memory cache; GET must load from SQLite and NOT leak OTP hash
    escrow_payment_gateway_service.escrow_vaults.clear()
    get_res = client.get("/api/payments/escrow/vaults/BK-ESC-901", headers={"X-User-Id": str(cust_uid)})
    assert get_res.status_code == 200
    loaded = get_res.get_json()["data"]
    assert loaded["gross_amount"] == 1180.0
    assert "handshake_otp_hash" not in loaded
    assert "_otp_hash" not in loaded

    # Third party cannot read vault
    assert client.get("/api/payments/escrow/vaults/BK-ESC-901", headers={"X-User-Id": str(other_uid)}).status_code == 403

    # Wrong OTP fails strictly (even '4921' fails unless that random OTP happened to be 4921)
    wrong_otp = "9999" if issued_otp != "9999" else "0000"
    bad_rel = client.post(
        "/api/payments/escrow/BK-ESC-901/release",
        headers={"X-User-Id": str(tech_uid)},
        json={"otp": wrong_otp},
    )
    assert bad_rel.status_code == 400

    # Customer places dispute hold -> blocks payout even with valid OTP
    hold_res = client.post(
        "/api/payments/escrow/BK-ESC-901/dispute-hold",
        headers={"X-User-Id": str(cust_uid)},
        json={"hold": True, "reason": "Cooling still weak after refill"},
    )
    assert hold_res.status_code == 200
    assert hold_res.get_json()["data"]["dispute_hold"] is True

    # Customer cannot unilaterally lift hold; only ADMIN can
    assert client.post(
        "/api/payments/escrow/BK-ESC-901/dispute-hold",
        headers={"X-User-Id": str(cust_uid)},
        json={"hold": False},
    ).status_code == 403

    blocked_rel = client.post(
        "/api/payments/escrow/BK-ESC-901/release",
        headers={"X-User-Id": str(admin_uid)},
        json={"otp": issued_otp},
    )
    assert blocked_rel.status_code == 409

    # Admin clears hold and releases payout with verified OTP
    assert client.post(
        "/api/payments/escrow/BK-ESC-901/dispute-hold",
        headers={"X-User-Id": str(admin_uid)},
        json={"hold": False, "reason": "Verified working cleanly"},
    ).status_code == 200

    ok_rel = client.post(
        "/api/payments/escrow/BK-ESC-901/release",
        headers={"X-User-Id": str(tech_uid)},
        json={"otp": issued_otp},
    )
    assert ok_rel.status_code == 200
    assert ok_rel.get_json()["data"]["status"] == "SETTLED_RELEASED"
    assert ok_rel.get_json()["data"]["payout_amount"] == 841.5

    # Admin ledger & trial balance are strictly balanced in DB (2 journal entries: deposit + release)
    assert client.get("/api/payments/escrow/ledger", headers={"X-User-Id": str(cust_uid)}).status_code == 403
    ledger_res = client.get("/api/payments/escrow/ledger", headers={"X-User-Id": str(admin_uid)})
    assert ledger_res.status_code == 200
    ledger_data = ledger_res.get_json()["data"]
    assert ledger_data["trial_balance"]["is_balanced"] is True
    assert ledger_data["trial_balance"]["total_entries_count"] == 2


def test_escrow_refund_flow_and_ledger_balance(escrow_app):
    with escrow_app.app_context():
        cust_uid, _, _, admin_uid = _seed_booking()

    client = escrow_app.test_client()
    client.post(
        "/api/payments/escrow/initiate",
        headers={"X-User-Id": str(cust_uid)},
        json={"booking_id": "BK-ESC-901", "gross_amount": 590.0},
    )

    # Customer cannot self-refund via admin endpoint
    assert client.post("/api/payments/escrow/BK-ESC-901/refund", headers={"X-User-Id": str(cust_uid)}).status_code == 403

    ref = client.post(
        "/api/payments/escrow/BK-ESC-901/refund",
        headers={"X-User-Id": str(admin_uid)},
        json={"reason": "Spare part unavailable"},
    )
    assert ref.status_code == 200
    assert ref.get_json()["data"]["status"] == "REFUNDED_TO_CUSTOMER"
    assert ref.get_json()["data"]["refunded_amount"] == 590.0

    tb = client.get("/api/payments/escrow/ledger", headers={"X-User-Id": str(admin_uid)}).get_json()["data"]["trial_balance"]
    assert tb["is_balanced"] is True
    assert tb["total_entries_count"] == 2
