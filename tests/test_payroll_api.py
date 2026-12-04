"""
API integration, state machine, RBAC, and IDOR tests for Incentives & Payroll (/api/incentives-payroll/*).
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
import backend.domains.incentives_payroll.models  # noqa: F401
from backend.domains.incentives_payroll.routes import incentives_payroll_bp


@pytest.fixture()
def payroll_app():
    app = create_app("testing")
    if incentives_payroll_bp.name not in app.blueprints:
        app.register_blueprint(incentives_payroll_bp)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_payroll_users():
    cust = User(email="pay.cust@fixconnect.test", phone="9080000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    t1 = User(email="pay.tech1@fixconnect.test", phone="9080000002", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    t2 = User(email="pay.tech2@fixconnect.test", phone="9080000003", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    adm = User(email="pay.adm@fixconnect.test", phone="9080000004", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, t1, t2, adm])
    db.session.commit()
    return cust.id, t1.id, t2.id, adm.id


def test_payroll_full_lifecycle_tiers_adjustments_slips_and_csv(payroll_app):
    with payroll_app.app_context():
        _cust_id, t1_id, t2_id, adm_id = _seed_payroll_users()

    client = payroll_app.test_client()

    # 1. Sync canonical SILVER / GOLD / PLATINUM tiers + upsert custom tier
    sync_resp = client.post("/api/incentives-payroll/tiers/sync", headers={"X-User-Id": str(adm_id)})
    assert sync_resp.status_code == 200
    codes = {t["tier_code"] for t in sync_resp.get_json()["data"]["tiers"]}
    assert {"SILVER", "GOLD", "PLATINUM"}.issubset(codes)

    custom_tier = client.post(
        "/api/incentives-payroll/tiers",
        headers={"X-User-Id": str(adm_id)},
        json={
            "tier_code": "PLATINUM",
            "tier_name": "Platinum SLA Elite",
            "min_sla_pct": "98.00",
            "min_jobs_completed": 20,
            "bonus_per_job": "175.00",
            "streak_multiplier_pct": "25.00",
        },
    )
    assert custom_tier.status_code == 201

    # 2. Record bonus & deduction adjustments for Tech 1 in 2026-11
    for payload in (
        {
            "technician_id": t1_id,
            "pay_month": "2026-11",
            "entry_type": "SLA_STREAK_BONUS",
            "amount": "300.00",
            "description": "Milestone streak appreciation",
        },
        {
            "technician_id": t1_id,
            "pay_month": "2026-11",
            "entry_type": "PENALTY_LATE_SLA",
            "amount": "200.00",
            "description": "Late arrival SLA breach on BK-1022",
        },
        {
            "technician_id": t1_id,
            "pay_month": "2026-11",
            "entry_type": "TOOL_DAMAGE_RECOVERY",
            "amount": "300.00",
            "description": "Manifold hose replacement recovery",
        },
    ):
        resp = client.post(
            "/api/incentives-payroll/adjustments",
            headers={"X-User-Id": str(adm_id)},
            json=payload,
        )
        assert resp.status_code == 201

    # 3. Preview and generate DRAFT payout slip for Tech 1 (INDIVIDUAL -> 1% TDS)
    slip_payload = {
        "technician_id": t1_id,
        "pay_month": "2026-11",
        "completed_jobs": 20,
        "sla_compliance_pct": "98.50",
        "base_payout": "20105.00",
        "consecutive_sla_passes": 12,
        "first_time_fix_count": 18,
        "entity_type": "INDIVIDUAL",
    }
    prev = client.post(
        "/api/incentives-payroll/slips/preview",
        headers={"X-User-Id": str(adm_id)},
        json=slip_payload,
    )
    assert prev.status_code == 200
    prev_data = prev.get_json()["data"]
    assert prev_data["tier_achieved"] == "PLATINUM"
    # Tier (3500) + Streak (875) + FTF (720) + Manual Bonus (300) = 5395.00
    assert prev_data["incentive_bonus_total"] == 5395.0
    # Deductions (200 + 300) = 500.00; Gross = 20105 + 5395 - 500 = 25000.00
    assert prev_data["deductions_total"] == 500.0
    assert prev_data["gross_payout"] == 25000.0
    assert prev_data["tds_194c_deducted"] == 250.0
    assert prev_data["net_payable"] == 24750.0

    gen = client.post(
        "/api/incentives-payroll/slips/generate",
        headers={"X-User-Id": str(adm_id)},
        json=slip_payload,
    )
    assert gen.status_code == 201
    slip = gen.get_json()["data"]
    slip_id = slip["id"]
    assert slip["status"] == "DRAFT"

    # Duplicate active slip for same technician + month blocked (409)
    dup = client.post(
        "/api/incentives-payroll/slips/generate",
        headers={"X-User-Id": str(adm_id)},
        json=slip_payload,
    )
    assert dup.status_code == 409

    # 4. State machine: DRAFT -> PAID directly rejected (409)
    skip = client.post(
        f"/api/incentives-payroll/slips/{slip_id}/transition",
        headers={"X-User-Id": str(adm_id)},
        json={"status": "PAID", "utr_reference": "UTR202611001"},
    )
    assert skip.status_code == 409

    # DRAFT -> APPROVED
    app_resp = client.post(
        f"/api/incentives-payroll/slips/{slip_id}/transition",
        headers={"X-User-Id": str(adm_id)},
        json={"status": "APPROVED"},
    )
    assert app_resp.status_code == 200
    assert app_resp.get_json()["data"]["status"] == "APPROVED"

    # APPROVED -> PAID requires valid UTR (missing -> 400)
    missing_utr = client.post(
        f"/api/incentives-payroll/slips/{slip_id}/transition",
        headers={"X-User-Id": str(adm_id)},
        json={"status": "PAID"},
    )
    assert missing_utr.status_code == 400

    paid_resp = client.post(
        f"/api/incentives-payroll/slips/{slip_id}/transition",
        headers={"X-User-Id": str(adm_id)},
        json={"status": "PAID", "utr_reference": "HDFC2026119988"},
    )
    assert paid_resp.status_code == 200
    assert paid_resp.get_json()["data"]["status"] == "PAID"
    assert paid_resp.get_json()["data"]["utr_reference"] == "HDFC2026119988"
    assert paid_resp.get_json()["data"]["paid_at"] is not None

    # Terminal PAID -> VOIDED blocked (409)
    after_paid = client.post(
        f"/api/incentives-payroll/slips/{slip_id}/transition",
        headers={"X-User-Id": str(adm_id)},
        json={"status": "VOIDED"},
    )
    assert after_paid.status_code == 409

    # 5. Voiding a DRAFT slip for Tech 2 allows regeneration + 2% COMPANY TDS check
    t2_payload = {
        "technician_id": t2_id,
        "pay_month": "2026-11",
        "completed_jobs": 15,
        "sla_compliance_pct": "95.00",
        "base_payout": "18500.00",
        "consecutive_sla_passes": 5,
        "first_time_fix_count": 10,
        "entity_type": "COMPANY",
    }
    t2_slip = client.post(
        "/api/incentives-payroll/slips/generate",
        headers={"X-User-Id": str(adm_id)},
        json=t2_payload,
    )
    assert t2_slip.status_code == 201
    t2_slip_id = t2_slip.get_json()["data"]["id"]
    # GOLD: 15 * 100 = 1500; Gross = 20000; 2% TDS = 400; Net = 19600
    assert t2_slip.get_json()["data"]["tds_194c_deducted"] == 400.0
    assert t2_slip.get_json()["data"]["net_payable"] == 19600.0

    void_resp = client.post(
        f"/api/incentives-payroll/slips/{t2_slip_id}/transition",
        headers={"X-User-Id": str(adm_id)},
        json={"status": "VOIDED"},
    )
    assert void_resp.status_code == 200

    regen_resp = client.post(
        "/api/incentives-payroll/slips/generate",
        headers={"X-User-Id": str(adm_id)},
        json=t2_payload,
    )
    assert regen_resp.status_code == 201

    # 6. CSV export contains generated slip number
    csv_resp = client.get("/api/incentives-payroll/slips.csv?pay_month=2026-11", headers={"X-User-Id": str(adm_id)})
    assert csv_resp.status_code == 200
    assert slip["slip_number"].encode() in csv_resp.data


def test_payroll_rbac_and_idor_isolation(payroll_app):
    with payroll_app.app_context():
        cust_id, t1_id, t2_id, adm_id = _seed_payroll_users()

    client = payroll_app.test_client()

    # Unauthenticated -> 401
    assert client.get("/api/incentives-payroll/slips").status_code == 401

    # Customer -> 403 across technician/admin endpoints
    assert client.get("/api/incentives-payroll/slips", headers={"X-User-Id": str(cust_id)}).status_code == 403
    assert client.get("/api/incentives-payroll/tiers", headers={"X-User-Id": str(cust_id)}).status_code == 403
    assert client.get("/api/incentives-payroll/summary", headers={"X-User-Id": str(cust_id)}).status_code == 403

    # Technician forbidden from admin mutations and CSV export
    assert client.post("/api/incentives-payroll/tiers/sync", headers={"X-User-Id": str(t1_id)}).status_code == 403
    assert client.post("/api/incentives-payroll/tiers", headers={"X-User-Id": str(t1_id)}, json={}).status_code == 403
    assert client.post("/api/incentives-payroll/adjustments", headers={"X-User-Id": str(t1_id)}, json={}).status_code == 403
    assert client.post("/api/incentives-payroll/slips/generate", headers={"X-User-Id": str(t1_id)}, json={}).status_code == 403
    assert client.get("/api/incentives-payroll/slips.csv", headers={"X-User-Id": str(t1_id)}).status_code == 403

    # Admin generates slip and adjustment for Tech 1
    assert (
        client.post(
            "/api/incentives-payroll/adjustments",
            headers={"X-User-Id": str(adm_id)},
            json={
                "technician_id": t1_id,
                "pay_month": "2026-12",
                "entry_type": "FTF_QUALITY_BONUS",
                "amount": "500.00",
                "description": "High FTF quality award",
            },
        ).status_code
        == 201
    )
    t1_slip_resp = client.post(
        "/api/incentives-payroll/slips/generate",
        headers={"X-User-Id": str(adm_id)},
        json={
            "technician_id": t1_id,
            "pay_month": "2026-12",
            "completed_jobs": 12,
            "sla_compliance_pct": "91.00",
            "base_payout": "15000.00",
            "consecutive_sla_passes": 4,
            "first_time_fix_count": 10,
        },
    )
    assert t1_slip_resp.status_code == 201
    t1_slip_id = t1_slip_resp.get_json()["data"]["id"]

    # Tech 1 can inspect own slip, adjustments, tiers, and summary
    own_slip = client.get(f"/api/incentives-payroll/slips/{t1_slip_id}", headers={"X-User-Id": str(t1_id)})
    assert own_slip.status_code == 200
    assert len(own_slip.get_json()["data"]["adjustments"]) == 1
    assert client.get("/api/incentives-payroll/tiers", headers={"X-User-Id": str(t1_id)}).status_code == 200
    assert client.get("/api/incentives-payroll/summary", headers={"X-User-Id": str(t1_id)}).status_code == 200

    # IDOR: Tech 2 cannot read Tech 1's slip, adjustments, or summary
    assert client.get(f"/api/incentives-payroll/slips/{t1_slip_id}", headers={"X-User-Id": str(t2_id)}).status_code == 403
    assert client.get(f"/api/incentives-payroll/slips?technician_id={t1_id}", headers={"X-User-Id": str(t2_id)}).status_code == 403
    assert client.get(f"/api/incentives-payroll/adjustments?technician_id={t1_id}", headers={"X-User-Id": str(t2_id)}).status_code == 403
    assert client.get(f"/api/incentives-payroll/summary?technician_id={t1_id}", headers={"X-User-Id": str(t2_id)}).status_code == 403

    # Tech 2 default listing only returns Tech 2's own (empty) slips
    t2_list = client.get("/api/incentives-payroll/slips", headers={"X-User-Id": str(t2_id)})
    assert t2_list.status_code == 200
    assert t2_list.get_json()["data"]["count"] == 0

    # Technician cannot transition slip status
    assert (
        client.post(
            f"/api/incentives-payroll/slips/{t1_slip_id}/transition",
            headers={"X-User-Id": str(t1_id)},
            json={"status": "APPROVED"},
        ).status_code
        == 403
    )
