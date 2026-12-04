"""
API integration and RBAC tests for Finance Reconciliation (/api/finance-recon/*).
"""

from datetime import date, timedelta
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User


@pytest.fixture()
def recon_app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_recon_users():
    cust = User(email="fin.cust@fixconnect.test", phone="9010000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    adm = User(email="fin.adm@fixconnect.test", phone="9010000002", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, adm])
    db.session.commit()
    return cust.id, adm.id


def test_finance_reconciliation_full_api_workflows(recon_app):
    with recon_app.app_context():
        _cust_id, adm_id = _seed_recon_users()

    client = recon_app.test_client()

    # Issue Credit Note -> reduces GSTR-3B liability
    cn = client.post(
        "/api/finance-recon/notes",
        headers={"X-User-Id": str(adm_id)},
        json={
            "note_type": "CREDIT_NOTE",
            "reason_code": "SLA_BREACH_CREDIT",
            "reference_invoice_number": "INV-2026-501",
            "taxable_adjustment": "2000.00",
        },
    )
    assert cn.status_code == 201
    assert cn.get_json()["data"]["total_note_amount"] == 2360.0

    # Refund batch workflow: PREPARED -> APPROVED -> DISBURSED
    rb = client.post(
        "/api/finance-recon/refund-batches",
        headers={"X-User-Id": str(adm_id)},
        json={"payment_rail": "UPI_IMPS", "item_count": 3, "total_refund_amount": "4500.00"},
    )
    assert rb.status_code == 201
    bid = rb.get_json()["data"]["id"]
    assert client.post(f"/api/finance-recon/refund-batches/{bid}/transition", headers={"X-User-Id": str(adm_id)}, json={"status": "APPROVED"}).status_code == 200
    assert client.post(f"/api/finance-recon/refund-batches/{bid}/transition", headers={"X-User-Id": str(adm_id)}, json={"status": "DISBURSED", "bank_utr": "HDFCUTR998811"}).status_code == 200

    # Chargeback workflow: OPEN -> EVIDENCE_SUBMITTED -> WON
    cb = client.post(
        "/api/finance-recon/chargebacks",
        headers={"X-User-Id": str(adm_id)},
        json={
            "booking_id": "BK-990",
            "gateway_txn_id": "pay_RZP_9911",
            "gateway_name": "RAZORPAY",
            "disputed_amount": "3200.00",
            "reason_code": "SERVICE_NOT_RENDERED",
            "evidence_due_date": (date.today() + timedelta(days=7)).isoformat(),
        },
    )
    assert cb.status_code == 201
    cid = cb.get_json()["data"]["id"]
    assert client.post(
        f"/api/finance-recon/chargebacks/{cid}/transition",
        headers={"X-User-Id": str(adm_id)},
        json={"status": "EVIDENCE_SUBMITTED", "representment_summary": "Signed customer OTP handshake & QA pass certificate attached."},
    ).status_code == 200
    won = client.post(f"/api/finance-recon/chargebacks/{cid}/transition", headers={"X-User-Id": str(adm_id)}, json={"status": "WON"})
    assert won.status_code == 200
    assert won.get_json()["data"]["loss_writeoff_amount"] == 0.0

    # Bank matching + CSV + GSTR-3B
    bm = client.post(
        "/api/finance-recon/bank-matches",
        headers={"X-User-Id": str(adm_id)},
        json={
            "statement_ref": "STMT-202612-01",
            "txn_date": date.today().isoformat(),
            "bank_amount": "4998.00",
            "ledger_reference_id": "BK-990",
            "ledger_amount": "5000.00",
        },
    )
    assert bm.status_code == 201
    assert bm.get_json()["data"]["match_status"] == "TOLERANCE_MATCHED"

    g3b = client.get("/api/finance-recon/gstr3b/summary?gross_output_gst=1000.00&eligible_purchase_itc=200.00", headers={"X-User-Id": str(adm_id)})
    assert g3b.status_code == 200
    assert g3b.get_json()["data"]["credit_notes_gst_reduction"] == 360.0
    assert g3b.get_json()["data"]["net_cash_gst_payable"] == 440.0

    csv_resp = client.get("/api/finance-recon/bank-matches.csv", headers={"X-User-Id": str(adm_id)})
    assert csv_resp.status_code == 200
    assert b"STMT-202612-01" in csv_resp.data


def test_finance_recon_rbac(recon_app):
    with recon_app.app_context():
        cust_id, _adm_id = _seed_recon_users()

    client = recon_app.test_client()
    assert client.get("/api/finance-recon/notes").status_code == 401
    assert client.get("/api/finance-recon/notes", headers={"X-User-Id": str(cust_id)}).status_code == 403
    assert client.post("/api/finance-recon/bank-matches", headers={"X-User-Id": str(cust_id)}, json={}).status_code == 403
