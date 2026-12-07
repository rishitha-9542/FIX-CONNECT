"""
API integration, PM auto-scheduler, billing/credit-hold workflow, and RBAC tests for /api/b2b/*.
"""

from datetime import date, timedelta
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import Technician, User
from backend.domains.branch_ops.validators import compute_gstin_check_char


def _gstin(prefix14: str) -> str:
    return prefix14 + compute_gstin_check_char(prefix14)


@pytest.fixture()
def b2b_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_b2b_actors():
    cust = User(email="b2b.cust@fixconnect.test", phone="9300000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech_u = User(email="b2b.tech@fixconnect.test", phone="9300000002", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    adm = User(email="b2b.adm@fixconnect.test", phone="9300000003", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, tech_u, adm])
    db.session.flush()
    tech = Technician(
        user_id=tech_u.id,
        name="Chiller Specialist",
        experience_years=9,
        base_area="Autonagar",
        city="Vijayawada",
        latitude=16.50,
        longitude=80.66,
        is_verified=True,
    )
    db.session.add(tech)
    db.session.commit()
    return cust.id, tech_u.id, tech.id, adm.id


def test_b2b_account_site_asset_pm_planner_work_orders_billing_and_credit_hold(b2b_app):
    with b2b_app.app_context():
        _cust_id, _tech_uid, tech_id, adm_id = _seed_b2b_actors()

    client = b2b_app.test_client()

    # Onboard account with Rs 15,000 credit limit so consolidated bill triggers CREDIT_HOLD,
    # then payment clears hold back to ACTIVE!
    acc_resp = client.post(
        "/api/b2b/accounts",
        headers={"X-User-Id": str(adm_id)},
        json={
            "account_code": "COLD-HUB-01",
            "company_name": "Andhra Cold Storage Ltd",
            "industry_sector": "COLD_CHAIN",
            "gstin": _gstin("37AABCU9603R1Z"),
            "billing_email": "finance@coldhub.in",
            "billing_address": "Plot 9, Autonagar Industrial Area, Vijayawada",
            "credit_limit": "15000.00",
            "payment_terms_days": 30,
            "sla_tier": "CRITICAL_4H",
        },
    )
    assert acc_resp.status_code == 201
    acc_id = acc_resp.get_json()["data"]["id"]

    site_resp = client.post(
        f"/api/b2b/accounts/{acc_id}/sites",
        headers={"X-User-Id": str(adm_id)},
        json={
            "site_code": "COLD-SITE-VJA",
            "site_name": "Autonagar Blast Freezer Bay",
            "city": "Vijayawada",
            "state_code": "AP",
            "pincode": "520007",
            "address": "Autonagar Gate 3",
            "contact_phone": "9888877777",
            "criticality_tier": "TIER_1",
        },
    )
    assert site_resp.status_code == 201
    site_id = site_resp.get_json()["data"]["id"]

    # Register asset with overdue PM interval (installed 120d ago, 90d interval)
    overdue_date = (date.today() - timedelta(days=120)).isoformat()
    asset_resp = client.post(
        f"/api/b2b/sites/{site_id}/assets",
        headers={"X-User-Id": str(adm_id)},
        json={
            "asset_tag": "CHILLER-01",
            "equipment_type": "INDUSTRIAL_CHILLER",
            "manufacturer": "BlueStar",
            "model_number": "BS-CH-40T",
            "serial_number": "BS40T2025001",
            "installed_on": overdue_date,
            "pm_interval_days": 90,
        },
    )
    assert asset_resp.status_code == 201

    # Run PM auto-planner twice -> idempotent creation of 1 PM work order
    pm1 = client.post("/api/b2b/jobs/auto-schedule-pm", headers={"X-User-Id": str(adm_id)}, json={})
    assert pm1.status_code == 200
    assert pm1.get_json()["data"]["created_work_orders_count"] == 1
    wo_id = pm1.get_json()["data"]["created_work_orders"][0]["id"]

    pm2 = client.post("/api/b2b/jobs/auto-schedule-pm", headers={"X-User-Id": str(adm_id)}, json={})
    assert pm2.get_json()["data"]["created_work_orders_count"] == 0

    # Transition OPEN -> ASSIGNED -> IN_PROGRESS -> VERIFIED_DONE (with Rs 18,000 charges)
    assert client.post(
        f"/api/b2b/work-orders/{wo_id}/transition",
        headers={"X-User-Id": str(adm_id)},
        json={"status": "ASSIGNED", "technician_id": tech_id},
    ).status_code == 200
    assert client.post(
        f"/api/b2b/work-orders/{wo_id}/transition",
        headers={"X-User-Id": str(adm_id)},
        json={"status": "IN_PROGRESS"},
    ).status_code == 200
    done = client.post(
        f"/api/b2b/work-orders/{wo_id}/transition",
        headers={"X-User-Id": str(adm_id)},
        json={"status": "VERIFIED_DONE", "labor_amount": "15000.00", "parts_amount": "3000.00", "force_sla_breached": False},
    )
    assert done.status_code == 200

    # Consolidate invoice -> net_payable = 18000 + 3240 GST - 360 TDS = 20880 > 15000 credit limit -> CREDIT_HOLD
    inv_resp = client.post(
        f"/api/b2b/accounts/{acc_id}/invoices/consolidate",
        headers={"X-User-Id": str(adm_id)},
        json={"billing_period": "2026-12"},
    )
    assert inv_resp.status_code == 201
    inv_data = inv_resp.get_json()["data"]
    assert inv_data["net_payable"] == 20880.0
    assert inv_data["account_status"] == "CREDIT_HOLD"

    # Attempting new WO during CREDIT_HOLD blocked -> 409
    assert client.post(
        "/api/b2b/work-orders",
        headers={"X-User-Id": str(adm_id)},
        json={"site_id": site_id, "work_type": "BREAKDOWN", "scope_summary": "Valve replacement"},
    ).status_code == 409

    # Pay invoice in full -> restores ACTIVE status!
    pay = client.post(
        f"/api/b2b/invoices/{inv_data['id']}/pay",
        headers={"X-User-Id": str(adm_id)},
        json={"amount": "20880.00"},
    )
    assert pay.status_code == 200
    assert pay.get_json()["data"]["status"] == "PAID"
    assert pay.get_json()["data"]["account_status"] == "ACTIVE"

    csv_resp = client.get("/api/b2b/analytics/ar-aging.csv", headers={"X-User-Id": str(adm_id)})
    assert csv_resp.status_code == 200
    assert b"SETTLED" in csv_resp.data


def test_b2b_rbac_security(b2b_app):
    with b2b_app.app_context():
        cust_id, tech_uid, _tech_id, _adm_id = _seed_b2b_actors()

    client = b2b_app.test_client()
    assert client.get("/api/b2b/accounts").status_code == 401
    assert client.get("/api/b2b/accounts", headers={"X-User-Id": str(cust_id)}).status_code == 403
    assert client.post("/api/b2b/accounts", headers={"X-User-Id": str(tech_uid)}, json={}).status_code == 403
    assert client.get("/api/b2b/analytics/overview", headers={"X-User-Id": str(cust_id)}).status_code == 403
