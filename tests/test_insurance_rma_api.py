"""
API integration, IDOR & RBAC tests for Insurance & OEM RMA (/api/insurance-rma/*).
"""

from datetime import date, timedelta
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User


@pytest.fixture()
def ins_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_users():
    cust1 = User(email="ins.cust1@fixconnect.test", phone="9020000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    cust2 = User(email="ins.cust2@fixconnect.test", phone="9020000002", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech = User(email="ins.tech@fixconnect.test", phone="9020000003", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    adm = User(email="ins.adm@fixconnect.test", phone="9020000004", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust1, cust2, tech, adm])
    db.session.commit()
    return cust1.id, cust2.id, tech.id, adm.id


def test_insurance_policy_claim_exhaustion_and_idor(ins_app):
    with ins_app.app_context():
        cust1_id, cust2_id, tech_id, adm_id = _seed_users()

    client = ins_app.test_client()
    today = date.today()
    start = today - timedelta(days=45)
    purchase = today - timedelta(days=200)

    # Quote preview
    quote_resp = client.post(
        "/api/insurance-rma/quotes",
        headers={"X-User-Id": str(cust1_id)},
        json={
            "appliance_category": "REFRIGERATOR",
            "brand_name": "Samsung",
            "model_number": "RT34",
            "serial_number": "SN-REF-1001",
            "invoice_value": 20000,
            "purchase_date": purchase.isoformat(),
            "start_date": start.isoformat(),
            "coverage_tier": "STANDARD_EXTENDED",
        },
    )
    assert quote_resp.status_code == 200
    assert quote_resp.get_json()["data"]["coverage_limit"] == 16000.0

    # Bind policy
    pol_resp = client.post(
        "/api/insurance-rma/policies",
        headers={"X-User-Id": str(cust1_id)},
        json={
            "appliance_category": "REFRIGERATOR",
            "brand_name": "Samsung",
            "model_number": "RT34",
            "serial_number": "SN-REF-1001",
            "invoice_value": 20000,
            "purchase_date": purchase.isoformat(),
            "start_date": start.isoformat(),
            "coverage_tier": "STANDARD_EXTENDED",
        },
    )
    assert pol_resp.status_code == 201
    pol_id = pol_resp.get_json()["data"]["id"]

    # Duplicate active serial rejected (409)
    dup_resp = client.post(
        "/api/insurance-rma/policies",
        headers={"X-User-Id": str(cust1_id)},
        json={
            "appliance_category": "REFRIGERATOR",
            "brand_name": "Samsung",
            "model_number": "RT34",
            "serial_number": "SN-REF-1001",
            "invoice_value": 20000,
            "purchase_date": purchase.isoformat(),
            "start_date": start.isoformat(),
            "coverage_tier": "STANDARD_EXTENDED",
        },
    )
    assert dup_resp.status_code == 409

    # Customer 2 IDOR block on policy inspect & claim filing
    assert client.get(f"/api/insurance-rma/policies/{pol_id}", headers={"X-User-Id": str(cust2_id)}).status_code == 403
    assert (
        client.post(
            "/api/insurance-rma/claims",
            headers={"X-User-Id": str(cust2_id)},
            json={
                "policy_id": pol_id,
                "claim_type": "COMPRESSOR_FAILURE",
                "incident_date": today.isoformat(),
                "claimed_amount": 5000,
                "description": "Compressor stopped cooling suddenly",
            },
        ).status_code
        == 403
    )

    # Technician RBAC blocked from creating policies
    assert (
        client.post(
            "/api/insurance-rma/policies",
            headers={"X-User-Id": str(tech_id)},
            json={
                "appliance_category": "AC",
                "brand_name": "LG",
                "model_number": "LG15",
                "serial_number": "SN-TECH-1",
                "invoice_value": 30000,
                "purchase_date": purchase.isoformat(),
            },
        ).status_code
        == 403
    )

    # Customer 1 files valid claim -> admin approves and settles full remaining limit
    clm_resp = client.post(
        "/api/insurance-rma/claims",
        headers={"X-User-Id": str(cust1_id)},
        json={
            "policy_id": pol_id,
            "claim_type": "COMPRESSOR_FAILURE",
            "incident_date": today.isoformat(),
            "claimed_amount": 25000,
            "description": "Inverter compressor seized with overload fault",
        },
    )
    assert clm_resp.status_code == 201
    claim_id = clm_resp.get_json()["data"]["id"]
    assert clm_resp.get_json()["data"]["approved_payout"] == 16000.0

    # Customer cannot adjudicate own claim
    assert (
        client.post(
            f"/api/insurance-rma/claims/{claim_id}/adjudicate",
            headers={"X-User-Id": str(cust1_id)},
            json={"target_status": "APPROVED"},
        ).status_code
        == 403
    )

    # Admin approves then settles -> policy becomes EXHAUSTED
    assert (
        client.post(
            f"/api/insurance-rma/claims/{claim_id}/adjudicate",
            headers={"X-User-Id": str(adm_id)},
            json={"target_status": "APPROVED", "adjudicator_notes": "Verified compressor failure"},
        ).status_code
        == 200
    )
    settle_resp = client.post(
        f"/api/insurance-rma/claims/{claim_id}/adjudicate",
        headers={"X-User-Id": str(adm_id)},
        json={"target_status": "SETTLED", "adjudicator_notes": "Settled to customer repair invoice"},
    )
    assert settle_resp.status_code == 200

    pol_after = client.get(f"/api/insurance-rma/policies/{pol_id}", headers={"X-User-Id": str(cust1_id)})
    assert pol_after.get_json()["data"]["status"] == "EXHAUSTED"
    assert pol_after.get_json()["data"]["remaining_coverage"] == 0.0


def test_oem_rma_workflow_and_vendor_credit_notes(ins_app):
    with ins_app.app_context():
        cust1_id, _c2, _t, adm_id = _seed_users()

    client = ins_app.test_client()

    # Non-admin blocked
    assert client.get("/api/insurance-rma/rma-orders", headers={"X-User-Id": str(cust1_id)}).status_code == 403

    rma_resp = client.post(
        "/api/insurance-rma/rma-orders",
        headers={"X-User-Id": str(adm_id)},
        json={
            "oem_vendor_name": "Daikin India OEM",
            "spare_part_sku": "DK-PCB-202",
            "part_description": "Outdoor Inverter Control Board",
            "serial_or_batch_code": "BATCH-DK-991",
            "fault_code": "DOA_DEFECTIVE",
            "quantity": 2,
            "unit_cost": 4500,
        },
    )
    assert rma_resp.status_code == 201
    rma_id = rma_resp.get_json()["data"]["id"]
    assert rma_resp.get_json()["data"]["claim_value"] == 9000.0

    # Transition INITIATED -> IN_TRANSIT_TO_OEM
    tr = client.post(
        f"/api/insurance-rma/rma-orders/{rma_id}/transition",
        headers={"X-User-Id": str(adm_id)},
        json={"return_status": "IN_TRANSIT_TO_OEM", "courier_awb": "BLUEDART-88912"},
    )
    assert tr.status_code == 200
    assert tr.get_json()["data"]["dispatched_at"] is not None

    # Issue partial/full vendor credit note -> transitions RMA to APPROVED_CREDIT
    cn = client.post(
        f"/api/insurance-rma/rma-orders/{rma_id}/credit-notes",
        headers={"X-User-Id": str(adm_id)},
        json={"credit_amount": 9000, "settlement_mode": "INVOICE_OFFSET", "notes": "OEM DOA full credit"},
    )
    assert cn.status_code == 201

    summary = client.get("/api/insurance-rma/summary", headers={"X-User-Id": str(adm_id)})
    assert summary.status_code == 200
    assert summary.get_json()["data"]["oem_rma"]["recovery_pct"] == 100.0
