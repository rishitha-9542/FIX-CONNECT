"""
API integration and RBAC/IDOR security tests for AMC Contracts (/api/amc/*).
"""

from datetime import date, timedelta
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import Customer, Technician, User
from backend.domains.amc_contracts.models import AMCSubscription


@pytest.fixture()
def amc_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_amc_actors():
    c1_u = User(email="amc.c1@fixconnect.test", phone="9500000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    c2_u = User(email="amc.c2@fixconnect.test", phone="9500000002", password_hash="x", role="CUSTOMER", status="ACTIVE")
    t1_u = User(email="amc.t1@fixconnect.test", phone="9500000003", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    a1_u = User(email="amc.a1@fixconnect.test", phone="9500000004", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([c1_u, c2_u, t1_u, a1_u])
    db.session.flush()
    db.session.add_all([
        Customer(user_id=c1_u.id, name="Ananya Rao", address="Benz Circle", area="Benz Circle", city="Vijayawada", pincode="520010"),
        Customer(user_id=c2_u.id, name="Karthik Varma", address="Patamata", area="Patamata", city="Vijayawada", pincode="520010"),
        Technician(user_id=t1_u.id, name="Venkat Tech", experience_years=5, base_area="Moghalrajpuram", city="Vijayawada", latitude=16.51, longitude=80.64, is_verified=True),
    ])
    db.session.commit()
    return c1_u.id, c2_u.id, t1_u.id, a1_u.id


def test_amc_full_lifecycle_quote_subscribe_visit_renew_cancel_and_revenue(amc_app):
    with amc_app.app_context():
        c1_id, _c2_id, _t1_id, a1_id = _seed_amc_actors()

    client = amc_app.test_client()

    # Admin creates GOLD AC 12M plan
    p_resp = client.post(
        "/api/amc/plans",
        headers={"X-User-Id": str(a1_id)},
        json={
            "plan_code": "AC-GOLD-12M",
            "name": "Gold Split AC Care",
            "tier": "GOLD",
            "device_category": "AIR_CONDITIONER",
            "duration_months": 12,
            "included_visits": 4,
            "visit_frequency": "QUARTERLY",
            "base_price": "4000.00",
            "parts_discount_pct": "20.00",
            "priority_sla_hours": 12,
            "features": ["4 Wet Services", "Gas Pressure Check"],
        },
    )
    assert p_resp.status_code == 201
    plan_id = p_resp.get_json()["data"]["id"]

    # Customer previews quote
    q_resp = client.post(
        f"/api/amc/plans/{plan_id}/quote",
        headers={"X-User-Id": str(c1_id)},
        json={"unit_count": 2},
    )
    assert q_resp.status_code == 200
    assert q_resp.get_json()["data"]["quote"]["multi_unit_discount_pct"] == 5.0

    # Customer subscribes
    start_day = date.today().isoformat()
    sub_resp = client.post(
        "/api/amc/subscriptions",
        headers={"X-User-Id": str(c1_id)},
        json={
            "plan_id": plan_id,
            "appliance_label": "Daikin 1.5T Inverter Split AC",
            "appliance_serial": "DKIN2026XY91",
            "service_address": "Door 12-4, Benz Circle Main Road, Vijayawada",
            "pincode": "520010",
            "start_date": start_day,
        },
    )
    assert sub_resp.status_code == 201
    sub_data = sub_resp.get_json()["data"]["subscription"]
    sub_id = sub_data["id"]
    visits = sub_data["visits"]
    assert len(visits) == 4
    v1_id = visits[0]["id"]
    v2_id = visits[1]["id"]

    # Reschedule visit 1 inside its allowable window (+2 days from window start or scheduled date)
    v1_target = date.fromisoformat(visits[0]["window_end_date"]).isoformat()
    resched = client.post(
        f"/api/amc/subscriptions/{sub_id}/visits/{v1_id}/reschedule",
        headers={"X-User-Id": str(c1_id)},
        json={"scheduled_date": v1_target},
    )
    assert resched.status_code == 200
    assert resched.get_json()["data"]["scheduled_date"] == v1_target

    # Customer consumes visit 1 and Admin completes it with SLA delay credit
    cons = client.post(
        f"/api/amc/subscriptions/{sub_id}/visits/{v1_id}/consume",
        headers={"X-User-Id": str(c1_id)},
        json={"booking_id": "BK-AMC-101"},
    )
    assert cons.status_code == 200
    assert cons.get_json()["data"]["visits_remaining"] == 3

    comp = client.post(
        f"/api/amc/subscriptions/{sub_id}/visits/{v1_id}/complete",
        headers={"X-User-Id": str(a1_id)},
        json={"inspection_notes": "Coil washed & checked", "dispatch_delay_hours": 18},
    )
    assert comp.status_code == 200
    assert comp.get_json()["data"]["sla_credit"]["eligible"] is True

    # Renew subscription (zero lapse -> 5% loyalty discount, appends 4 more visits)
    renew = client.post(
        f"/api/amc/subscriptions/{sub_id}/renew",
        headers={"X-User-Id": str(c1_id)},
        json={},
    )
    assert renew.status_code == 200
    assert renew.get_json()["data"]["zero_lapse_loyalty_applied"] is True
    assert renew.get_json()["data"]["added_visits_count"] == 4

    # Cancel subscription -> cancels remaining UPCOMING visits (including v2) & sets refund_amount
    canc = client.post(
        f"/api/amc/subscriptions/{sub_id}/cancel",
        headers={"X-User-Id": str(c1_id)},
        json={"reason": "Relocating out of city"},
    )
    assert canc.status_code == 200
    canc_sub = canc.get_json()["data"]["subscription"]
    assert canc_sub["status"] == "CANCELLED"
    assert canc_sub["refund_amount"] > 0
    v2_after = next(v for v in canc_sub["visits"] if v["id"] == v2_id)
    assert v2_after["status"] == "CANCELLED"

    # Revenue schedule & expiration sweep
    rev = client.get("/api/amc/analytics/revenue-schedule", headers={"X-User-Id": str(a1_id)})
    assert rev.status_code == 200
    assert rev.get_json()["data"]["summary"]["total_contracts"] == 1


def test_amc_rbac_idor_and_expiration_sweep(amc_app):
    with amc_app.app_context():
        c1_id, c2_id, t1_id, a1_id = _seed_amc_actors()

    client = amc_app.test_client()
    assert client.get("/api/amc/plans").status_code == 401
    assert client.post("/api/amc/plans", headers={"X-User-Id": str(c1_id)}, json={}).status_code == 403
    assert client.post("/api/amc/plans", headers={"X-User-Id": str(t1_id)}, json={}).status_code == 403
    assert client.post("/api/amc/jobs/sweep-expirations", headers={"X-User-Id": str(c1_id)}).status_code == 403

    p_resp = client.post(
        "/api/amc/plans",
        headers={"X-User-Id": str(a1_id)},
        json={
            "plan_code": "RO-PLAT-6M",
            "name": "RO Platinum 6M",
            "tier": "PLATINUM",
            "device_category": "WATER_PURIFIER",
            "duration_months": 6,
            "included_visits": 2,
            "visit_frequency": "QUARTERLY",
            "base_price": "1800.00",
        },
    )
    pid = p_resp.get_json()["data"]["id"]
    sub_resp = client.post(
        "/api/amc/subscriptions",
        headers={"X-User-Id": str(c1_id)},
        json={
            "plan_id": pid,
            "appliance_label": "Kent Grand Plus",
            "appliance_serial": "KENTRO202601",
            "service_address": "12-10 Patamata Main Rd",
            "pincode": "520010",
        },
    )
    sub_id = sub_resp.get_json()["data"]["subscription"]["id"]
    visit_id = sub_resp.get_json()["data"]["subscription"]["visits"][0]["id"]

    # Customer 2 IDOR isolation -> 403
    assert client.get(f"/api/amc/subscriptions/{sub_id}", headers={"X-User-Id": str(c2_id)}).status_code == 403
    assert client.post(
        f"/api/amc/subscriptions/{sub_id}/visits/{visit_id}/consume",
        headers={"X-User-Id": str(c2_id)},
        json={},
    ).status_code == 403
    assert client.post(
        f"/api/amc/subscriptions/{sub_id}/cancel",
        headers={"X-User-Id": str(c2_id)},
        json={},
    ).status_code == 403

    # Simulate past end_date -> sweep marks EXPIRED
    with amc_app.app_context():
        row = db.session.get(AMCSubscription, sub_id)
        row.end_date = date.today() - timedelta(days=2)
        db.session.commit()

    sweep = client.post("/api/amc/jobs/sweep-expirations", headers={"X-User-Id": str(a1_id)}, json={})
    assert sweep.status_code == 200
    assert sweep.get_json()["data"]["expired_count"] == 1
