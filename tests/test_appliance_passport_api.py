"""
API integration, ownership transfer, trade-in lifecycle, and RBAC/IDOR security tests
for Appliance Passport (/api/appliances/*).
"""

from datetime import date, timedelta
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import Customer, User


@pytest.fixture()
def passport_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_passport_users():
    c1_u = User(email="pp.c1@fixconnect.test", phone="9100000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    c2_u = User(email="pp.c2@fixconnect.test", phone="9100000002", password_hash="x", role="CUSTOMER", status="ACTIVE")
    t1_u = User(email="pp.t1@fixconnect.test", phone="9100000003", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    a1_u = User(email="pp.a1@fixconnect.test", phone="9100000004", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([c1_u, c2_u, t1_u, a1_u])
    db.session.flush()
    db.session.add_all([
        Customer(user_id=c1_u.id, name="Sita Devi", address="Benz Circle", area="Benz Circle", city="Vijayawada", pincode="520010"),
        Customer(user_id=c2_u.id, name="Mohan Kumar", address="Patamata", area="Patamata", city="Vijayawada", pincode="520010"),
    ])
    db.session.commit()
    return c1_u.id, c2_u.id, t1_u.id, a1_u.id


def test_appliance_passport_lifecycle_ber_transfer_and_trade_in(passport_app):
    with passport_app.app_context():
        c1_id, c2_id, _t1_id, a1_id = _seed_passport_users()

    client = passport_app.test_client()
    pdate = (date.today() - timedelta(days=1825)).isoformat()

    # Customer 1 registers washing machine with high Krishna water TDS
    reg = client.post(
        "/api/appliances",
        headers={"X-User-Id": str(c1_id)},
        json={
            "nickname": "Balcony LG Washer",
            "device_category": "WASHING_MACHINE",
            "brand": "LG",
            "model_number": "FHM1207",
            "serial_number": "LGWM2021XYZ9",
            "purchase_date": pdate,
            "purchase_price": "32000.00",
            "pincode": "520010",
            "water_tds_ppm": 720,
        },
    )
    assert reg.status_code == 201
    app_data = reg.get_json()["data"]
    aid = app_data["id"]

    # Duplicate serial rejected -> 409
    dup = client.post(
        "/api/appliances",
        headers={"X-User-Id": str(c2_id)},
        json={
            "nickname": "Stolen Serial",
            "device_category": "WASHING_MACHINE",
            "brand": "LG",
            "model_number": "FHM1207",
            "serial_number": "LGWM2021XYZ9",
            "purchase_date": pdate,
            "purchase_price": "32000.00",
        },
    )
    assert dup.status_code == 409

    # Customer 2 IDOR access blocked before transfer -> 403
    assert client.get(f"/api/appliances/{aid}", headers={"X-User-Id": str(c2_id)}).status_code == 403

    # Log repair event -> updates cumulative_repair_spend & service_count
    ev = client.post(
        f"/api/appliances/{aid}/service-events",
        headers={"X-User-Id": str(c1_id)},
        json={
            "event_type": "REPAIR",
            "booking_id": "BK-PP-1",
            "repair_cost": "4500.00",
            "technician_notes": "Replaced drum spider and heater element.",
        },
    )
    assert ev.status_code == 201
    assert ev.get_json()["data"]["appliance"]["service_count"] == 1
    assert ev.get_json()["data"]["appliance"]["cumulative_repair_spend"] == 4500.0

    # Evaluate BER with proposed motor replacement Rs 6500
    ber = client.post(
        f"/api/appliances/{aid}/ber-evaluate",
        headers={"X-User-Id": str(c1_id)},
        json={"proposed_repair_cost": "6500.00"},
    )
    assert ber.status_code == 200
    assert ber.get_json()["data"]["ber_triggered"] is True

    # Customer 1 transfers ownership to Customer 2
    xfer = client.post(
        f"/api/appliances/{aid}/transfer",
        headers={"X-User-Id": str(c1_id)},
        json={"target_customer_email": "pp.c2@fixconnect.test", "notes": "Sold on upgrade"},
    )
    assert xfer.status_code == 200

    # Customer 1 now gets 403; Customer 2 can inspect, generate trade-in quote & accept it
    assert client.get(f"/api/appliances/{aid}", headers={"X-User-Id": str(c1_id)}).status_code == 403
    c2_detail = client.get(f"/api/appliances/{aid}", headers={"X-User-Id": str(c2_id)})
    assert c2_detail.status_code == 200
    assert len(c2_detail.get_json()["data"]["transfers"]) == 1

    quote = client.post(
        f"/api/appliances/{aid}/trade-in-quote",
        headers={"X-User-Id": str(c2_id)},
        json={"proposed_repair_cost": "6500.00"},
    )
    assert quote.status_code == 201
    qid = quote.get_json()["data"]["id"]

    acc = client.post(
        f"/api/appliances/trade-in/{qid}/accept",
        headers={"X-User-Id": str(c2_id)},
        json={"mode": "RECYCLED_EWASTE"},
    )
    assert acc.status_code == 200
    assert acc.get_json()["data"]["appliance"]["status"] == "RECYCLED_EWASTE"

    ov = client.get("/api/appliances/analytics/overview", headers={"X-User-Id": str(a1_id)})
    assert ov.status_code == 200
    assert ov.get_json()["data"]["traded_or_recycled_count"] == 1


def test_appliance_passport_rbac(passport_app):
    with passport_app.app_context():
        c1_id, _c2_id, t1_id, _a1_id = _seed_passport_users()

    client = passport_app.test_client()
    assert client.get("/api/appliances/my").status_code == 401
    assert client.post("/api/appliances", headers={"X-User-Id": str(t1_id)}, json={}).status_code == 403
    assert client.get("/api/appliances/analytics/overview", headers={"X-User-Id": str(c1_id)}).status_code == 403
