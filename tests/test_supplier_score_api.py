"""
API integration & RBAC tests for Supplier Scorecards (/api/supplier-scorecards/*).
"""

from datetime import date, timedelta
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
from backend.domains.supplier_scorecards.routes import supplier_scorecards_bp


@pytest.fixture()
def sup_app():
    app = create_app("testing")
    import backend.domains.supplier_scorecards.models  # noqa: F401

    if "supplier_scorecards" not in app.blueprints:
        app.register_blueprint(supplier_scorecards_bp)

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_users():
    cust = User(
        email="sup.cust@fixconnect.test",
        phone="9080000001",
        password_hash="x",
        role="CUSTOMER",
        status="ACTIVE",
    )
    tech = User(
        email="sup.tech@fixconnect.test",
        phone="9080000002",
        password_hash="x",
        role="TECHNICIAN",
        status="ACTIVE",
    )
    adm = User(
        email="sup.adm@fixconnect.test",
        phone="9080000003",
        password_hash="x",
        role="ADMIN",
        status="ACTIVE",
    )
    db.session.add_all([cust, tech, adm])
    db.session.commit()
    return cust.id, tech.id, adm.id


def test_rbac_blocks_non_admin_and_unauthenticated(sup_app):
    with sup_app.app_context():
        cust_id, tech_id, _ = _seed_users()

    client = sup_app.test_client()

    # Unauthenticated -> 401
    assert client.get("/api/supplier-scorecards/suppliers").status_code == 401
    assert client.post("/api/supplier-scorecards/suppliers", json={}).status_code == 401

    # Customer & Technician -> 403 across endpoints
    for uid in (cust_id, tech_id):
        hdr = {"X-User-Id": str(uid)}
        assert client.get("/api/supplier-scorecards/suppliers", headers=hdr).status_code == 403
        assert client.post("/api/supplier-scorecards/suppliers", headers=hdr, json={}).status_code == 403
        assert client.get("/api/supplier-scorecards/summary", headers=hdr).status_code == 403
        assert client.get("/api/supplier-scorecards/capa", headers=hdr).status_code == 403


def test_supplier_kyc_scoring_auto_downgrade_blacklist_and_reinstate(sup_app):
    with sup_app.app_context():
        _, _, adm_id = _seed_users()

    client = sup_app.test_client()
    hdr = {"X-User-Id": str(adm_id)}

    # 1. Onboard supplier
    create_resp = client.post(
        "/api/supplier-scorecards/suppliers",
        headers=hdr,
        json={
            "legal_name": "Vijayawada Cooling Components Ltd",
            "gstin": "37AABCU9603R1ZM",
            "pan_number": "AABCU9603R",
            "msme_udyam_ref": "UDYAM-AP-06-0012345",
            "tier": "APPROVED",
            "credit_days": 45,
        },
    )
    assert create_resp.status_code == 201
    supplier = create_resp.get_json()["data"]
    sup_id = supplier["id"]
    assert supplier["kyc_verified"] is False
    assert supplier["tier"] == "APPROVED"

    # Duplicate GSTIN -> 409
    dup_resp = client.post(
        "/api/supplier-scorecards/suppliers",
        headers=hdr,
        json={
            "legal_name": "Duplicate GSTIN Co",
            "gstin": "37AABCU9603R1ZM",
        },
    )
    assert dup_resp.status_code == 409

    # 2. Verify KYC
    kyc_resp = client.post(
        f"/api/supplier-scorecards/suppliers/{sup_id}/verify-kyc",
        headers=hdr,
        json={"kyc_verified": True},
    )
    assert kyc_resp.status_code == 200
    assert kyc_resp.get_json()["data"]["kyc_verified"] is True

    # 3. Record strong period (2026-09) -> A_PLUS, stays APPROVED
    m1 = client.post(
        f"/api/supplier-scorecards/suppliers/{sup_id}/metrics",
        headers=hdr,
        json={
            "period_month": "2026-09",
            "total_orders": 50,
            "on_time_orders": 49,
            "units_supplied": 2000,
            "defective_units": 2,
            "invoice_accuracy_pct": 99.0,
            "lead_time_avg_days": 2.5,
        },
    )
    assert m1.status_code == 201
    m1_data = m1.get_json()["data"]
    assert m1_data["metric"]["rating_grade"] == "A_PLUS"
    assert m1_data["supplier"]["tier"] == "APPROVED"

    # Duplicate period_month -> 409
    assert (
        client.post(
            f"/api/supplier-scorecards/suppliers/{sup_id}/metrics",
            headers=hdr,
            json={
                "period_month": "2026-09",
                "total_orders": 10,
                "on_time_orders": 10,
                "units_supplied": 100,
                "defective_units": 0,
            },
        ).status_code
        == 409
    )

    # 4. Record Grade C period (2026-10) -> auto-downgrades to PROBATION
    # OTD=60% (24), PPM=12500->50 (17.5), Inv=60% (9), KYC=True (10) => 60.50 -> C
    m2 = client.post(
        f"/api/supplier-scorecards/suppliers/{sup_id}/metrics",
        headers=hdr,
        json={
            "period_month": "2026-10",
            "total_orders": 20,
            "on_time_orders": 12,
            "units_supplied": 800,
            "defective_units": 10,
            "invoice_accuracy_pct": 60.0,
            "lead_time_avg_days": 6.5,
        },
    )
    assert m2.status_code == 201
    m2_data = m2.get_json()["data"]
    assert m2_data["metric"]["rating_grade"] == "C"
    assert m2_data["supplier"]["tier"] == "PROBATION"
    assert m2_data["tier_transition"]["downgraded"] is True

    # 5. First critical period (2026-11): PPM > 25000 (30000 PPM) -> remains PROBATION
    m3 = client.post(
        f"/api/supplier-scorecards/suppliers/{sup_id}/metrics",
        headers=hdr,
        json={
            "period_month": "2026-11",
            "total_orders": 20,
            "on_time_orders": 18,
            "units_supplied": 1000,
            "defective_units": 30,
            "invoice_accuracy_pct": 90.0,
            "lead_time_avg_days": 4.0,
        },
    )
    assert m3.status_code == 201
    assert m3.get_json()["data"]["metric"]["defect_ppm"] == 30000.0
    assert m3.get_json()["data"]["supplier"]["tier"] == "PROBATION"

    # 6. Second consecutive critical period (2026-12): score < 50 -> auto-BLACKLISTED
    m4 = client.post(
        f"/api/supplier-scorecards/suppliers/{sup_id}/metrics",
        headers=hdr,
        json={
            "period_month": "2026-12",
            "total_orders": 20,
            "on_time_orders": 5,
            "units_supplied": 1000,
            "defective_units": 20,
            "invoice_accuracy_pct": 50.0,
            "lead_time_avg_days": 9.0,
        },
    )
    assert m4.status_code == 201
    m4_data = m4.get_json()["data"]
    assert m4_data["metric"]["composite_score"] < 50.0
    assert m4_data["supplier"]["tier"] == "BLACKLISTED"
    assert "consecutive critical" in m4_data["supplier"]["blacklist_reason"]

    # Blocked while BLACKLISTED
    assert (
        client.post(
            f"/api/supplier-scorecards/suppliers/{sup_id}/metrics",
            headers=hdr,
            json={
                "period_month": "2027-01",
                "total_orders": 10,
                "on_time_orders": 10,
                "units_supplied": 100,
                "defective_units": 0,
            },
        ).status_code
        == 409
    )

    # 7. Reinstate supplier -> PROBATION, then manual blacklist
    reinstate = client.post(
        f"/api/supplier-scorecards/suppliers/{sup_id}/reinstate",
        headers=hdr,
        json={"tier": "PROBATION"},
    )
    assert reinstate.status_code == 200
    assert reinstate.get_json()["data"]["tier"] == "PROBATION"
    assert reinstate.get_json()["data"]["blacklist_reason"] is None

    manual_bl = client.post(
        f"/api/supplier-scorecards/suppliers/{sup_id}/blacklist",
        headers=hdr,
        json={"reason": "Failed quality re-audit on compressor coils"},
    )
    assert manual_bl.status_code == 200
    assert manual_bl.get_json()["data"]["tier"] == "BLACKLISTED"


def test_capa_issuance_lifecycle_and_dashboard_summary(sup_app):
    with sup_app.app_context():
        _, _, adm_id = _seed_users()

    client = sup_app.test_client()
    hdr = {"X-User-Id": str(adm_id)}

    sup_resp = client.post(
        "/api/supplier-scorecards/suppliers",
        headers=hdr,
        json={
            "legal_name": "Andhra PCB Assemblies",
            "gstin": "37AAACB2894G1ZB",
            "kyc_verified": True,
        },
    )
    assert sup_resp.status_code == 201
    sup_id = sup_resp.get_json()["data"]["id"]

    target_date = (date.today() + timedelta(days=14)).isoformat()
    capa_resp = client.post(
        f"/api/supplier-scorecards/suppliers/{sup_id}/capa",
        headers=hdr,
        json={
            "trigger_reason": "Batch #44 solder bridge defects exceeded 25k PPM",
            "target_date": target_date,
        },
    )
    assert capa_resp.status_code == 201
    capa_id = capa_resp.get_json()["data"]["id"]
    assert capa_resp.get_json()["data"]["status"] == "OPEN"

    # Submitting without corrective_plan -> 400
    assert (
        client.patch(
            f"/api/supplier-scorecards/capa/{capa_id}",
            headers=hdr,
            json={"status": "SUBMITTED"},
        ).status_code
        == 400
    )

    # Submit corrective plan -> SUBMITTED
    sub = client.patch(
        f"/api/supplier-scorecards/capa/{capa_id}",
        headers=hdr,
        json={
            "status": "SUBMITTED",
            "corrective_plan": "Recalibrate wave soldering & 100% AOI check",
        },
    )
    assert sub.status_code == 200
    assert sub.get_json()["data"]["status"] == "SUBMITTED"

    # Close CAPA -> VERIFIED_CLOSED
    closed = client.post(
        f"/api/supplier-scorecards/capa/{capa_id}/close",
        headers=hdr,
        json={},
    )
    assert closed.status_code == 200
    assert closed.get_json()["data"]["status"] == "VERIFIED_CLOSED"
    assert closed.get_json()["data"]["closed_at"] is not None

    # Cannot transition out of VERIFIED_CLOSED -> 409
    assert (
        client.patch(
            f"/api/supplier-scorecards/capa/{capa_id}",
            headers=hdr,
            json={"status": "ESCALATED"},
        ).status_code
        == 409
    )

    # Summary & detail checks
    detail = client.get(f"/api/supplier-scorecards/suppliers/{sup_id}", headers=hdr)
    assert detail.status_code == 200
    assert len(detail.get_json()["data"]["capa_actions"]) == 1

    summary = client.get("/api/supplier-scorecards/summary", headers=hdr)
    assert summary.status_code == 200
    assert summary.get_json()["data"]["total_suppliers"] == 1
    assert summary.get_json()["data"]["open_capa_count"] == 0
