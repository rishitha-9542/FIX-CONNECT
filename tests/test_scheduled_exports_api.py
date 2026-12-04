"""
API integration & RBAC tests for Scheduled Exports (/api/scheduled-exports/*).
"""

from datetime import date, datetime, timedelta
from decimal import Decimal
import json
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import Booking, Customer, Payment, SparePartRecord, Technician, User, WarrantyClaim
import backend.domains.scheduled_exports.models  # noqa: F401
from backend.domains.scheduled_exports.models import AsyncExportArtifact, ScheduledBriefingJob
from backend.domains.scheduled_exports.routes import scheduled_exports_bp


@pytest.fixture()
def exports_app():
    app = create_app("testing")
    if "scheduled_exports" not in app.blueprints:
        app.register_blueprint(scheduled_exports_bp)

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_operational_data():
    cust_user = User(email="exp.cust@fixconnect.test", phone="9090000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech_user = User(email="exp.tech@fixconnect.test", phone="9090000002", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    adm_user = User(email="exp.adm@fixconnect.test", phone="9090000003", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust_user, tech_user, adm_user])
    db.session.flush()

    customer = Customer(
        user_id=cust_user.id,
        name='=HYPERLINK("http://malicious.test","EvilCustomer")',
        address="12 MG Road",
        area="Benz Circle",
        pincode="520010",
    )
    technician = Technician(
        user_id=tech_user.id,
        name="Suresh Kumar",
        specialty="AC & Refrigeration",
        completed_jobs=42,
        rating=Decimal("4.85"),
        on_time_rate=Decimal("96.50"),
        response_rate=Decimal("99.00"),
        reliability_score=94,
        base_area="Benz Circle",
        city="Vijayawada",
        status="ACTIVE",
        availability="AVAILABLE",
    )
    db.session.add_all([customer, technician])
    db.session.flush()

    booking = Booking(
        id="BK-EXP-1001",
        customer_id=customer.id,
        technician_id=technician.id,
        device_category="Split AC",
        device_brand="LG",
        device_model="Dual Inverter",
        problem_description="Low cooling",
        booking_date=date(2026, 12, 1),
        time_slot="MORNING",
        customer_address="12 MG Road",
        customer_area="Benz Circle",
        customer_pincode="520010",
        customer_lat=Decimal("16.5062"),
        customer_lon=Decimal("80.6480"),
        booking_fee=Decimal("0.00"),
        status="COMPLETED",
    )
    db.session.add(booking)
    db.session.flush()

    payment = Payment(
        booking_id=booking.id,
        customer_id=customer.id,
        amount=Decimal("1180.00"),
        payment_type="FULL_REPAIR",
        payment_method="UPI_SIMULATION",
        payment_status="COMPLETED",
        transaction_id="TXN-EXP-9001",
        paid_at=datetime(2024, 1, 15, 14, 30, 0),
    )
    part = SparePartRecord(
        part_id="PART-EXP-01",
        name="Inverter PCB Board",
        category="AC_ELECTRONICS",
        sku="OEM-AC-PCB-01",
        base_price=Decimal("2000.00"),
        gst_percent=Decimal("18.00"),
        stock_quantity=5,
        reorder_threshold=10,
        is_oem_certified=True,
    )
    warranty = WarrantyClaim(
        id="WC-EXP-01",
        original_booking_id=booking.id,
        customer_id=customer.id,
        technician_id=technician.id,
        symptom="Compressor trip",
        claim_date="2024-01-15",
        days_since_repair=2,
        is_covered=True,
        status="APPROVED_ZERO_FEE",
        inspection_fee_charged=Decimal("0.00"),
        labor_fee_charged=Decimal("0.00"),
        created_at=datetime(2024, 1, 15, 16, 0, 0),
    )
    db.session.add_all([payment, part, warranty])
    db.session.commit()
    return cust_user.id, tech_user.id, adm_user.id


def test_rbac_blocks_non_admins(exports_app):
    with exports_app.app_context():
        cust_id, tech_id, _ = _seed_operational_data()

    client = exports_app.test_client()

    assert client.get("/api/scheduled-exports/filters").status_code == 401
    assert client.get("/api/scheduled-exports/filters", headers={"X-User-Id": str(cust_id)}).status_code == 403
    assert client.get("/api/scheduled-exports/schedules", headers={"X-User-Id": str(tech_id)}).status_code == 403
    assert client.post("/api/scheduled-exports/jobs/run", headers={"X-User-Id": str(cust_id)}, json={}).status_code == 403
    assert client.get("/api/scheduled-exports/jobs/history", headers={"X-User-Id": str(tech_id)}).status_code == 403
    assert client.get("/api/scheduled-exports/jobs/1/download?token=abc", headers={"X-User-Id": str(cust_id)}).status_code == 403


def test_filters_schedules_signed_download_and_tamper_guards(exports_app):
    with exports_app.app_context():
        _, _, adm_id = _seed_operational_data()

    client = exports_app.test_client()
    adm_hdr = {"X-User-Id": str(adm_id)}

    # 1. Invalid filter rejected (start_date > end_date)
    bad_flt = client.post(
        "/api/scheduled-exports/filters",
        headers=adm_hdr,
        json={
            "filter_code": "BAD_DATE_FILTER",
            "name": "Bad Dates",
            "dataset_key": "BOOKINGS_LEDGER",
            "filter_params": {"start_date": "2026-12-10", "end_date": "2026-12-01"},
        },
    )
    assert bad_flt.status_code == 400

    # 2. Create saved filter for BOOKINGS_LEDGER
    ok_flt = client.post(
        "/api/scheduled-exports/filters",
        headers=adm_hdr,
        json={
            "filter_code": "COMPLETED_BOOKINGS_DEC",
            "name": "Completed Bookings Dec",
            "dataset_key": "BOOKINGS_LEDGER",
            "filter_params": {"status": "COMPLETED", "start_date": "2026-12-01", "end_date": "2026-12-31"},
        },
    )
    assert ok_flt.status_code == 201
    flt_id = ok_flt.get_json()["data"]["id"]

    # Duplicate filter_code -> 409
    dup_flt = client.post(
        "/api/scheduled-exports/filters",
        headers=adm_hdr,
        json={
            "filter_code": "COMPLETED_BOOKINGS_DEC",
            "name": "Duplicate",
            "dataset_key": "BOOKINGS_LEDGER",
        },
    )
    assert dup_flt.status_code == 409

    # 3. Create schedule linked to saved filter
    bad_sch = client.post(
        "/api/scheduled-exports/schedules",
        headers=adm_hdr,
        json={
            "schedule_ref": "SCH_DAILY_BK",
            "name": "Bad Email Schedule",
            "filter_id": flt_id,
            "cadence": "DAILY_0800",
            "output_format": "CSV",
            "recipients": ["invalid-email"],
        },
    )
    assert bad_sch.status_code == 400

    ok_sch = client.post(
        "/api/scheduled-exports/schedules",
        headers=adm_hdr,
        json={
            "schedule_ref": "SCH_DAILY_BK",
            "name": "Daily Completed Bookings CSV",
            "filter_id": flt_id,
            "cadence": "DAILY_0800",
            "output_format": "CSV",
            "recipients": ["ops@fixconnect.in", "cfo@fixconnect.in"],
        },
    )
    assert ok_sch.status_code == 201
    sch_id = ok_sch.get_json()["data"]["id"]
    assert ok_sch.get_json()["data"]["next_run_at"] is not None

    # 4. Run schedule export job -> verifies CSV formula injection guard & signed token
    run_resp = client.post(
        "/api/scheduled-exports/jobs/run",
        headers=adm_hdr,
        json={"schedule_id": sch_id, "ttl_minutes": 45},
    )
    assert run_resp.status_code == 201
    job = run_resp.get_json()["data"]
    assert job["status"] == "READY"
    assert job["row_count"] == 1
    assert job["file_size_bytes"] > 0
    assert len(job["content_sha256"]) == 64
    assert job["signed_token"]

    # 5. Verified download succeeds and neutralizes '=HYPERLINK(...)'
    dl_ok = client.get(
        f"/api/scheduled-exports/jobs/{job['id']}/download?token={job['signed_token']}",
        headers=adm_hdr,
    )
    assert dl_ok.status_code == 200
    assert dl_ok.headers["X-Content-SHA256"] == job["content_sha256"]
    csv_body = dl_ok.get_data(as_text=True)
    assert "BK-EXP-1001" in csv_body
    assert "'=HYPERLINK" in csv_body

    # 6. Negative download security checks: missing / forged token -> 403
    assert client.get(f"/api/scheduled-exports/jobs/{job['id']}/download", headers=adm_hdr).status_code == 403
    assert client.get(f"/api/scheduled-exports/jobs/{job['id']}/download?token=forged.123.abc", headers=adm_hdr).status_code == 403

    # 7. Checksum tamper guard -> 409
    with exports_app.app_context():
        art = db.session.get(AsyncExportArtifact, job["id"])
        original_body = art.content_body
        art.content_body = original_body + "\ntampered"
        db.session.commit()

    tamper_dl = client.get(
        f"/api/scheduled-exports/jobs/{job['id']}/download?token={job['signed_token']}",
        headers=adm_hdr,
    )
    assert tamper_dl.status_code == 409

    # Restore body and test expiry guard -> 410 & status transitions to EXPIRED
    with exports_app.app_context():
        art = db.session.get(AsyncExportArtifact, job["id"])
        art.content_body = original_body
        art.token_expires_at = datetime.utcnow() - timedelta(minutes=5)
        db.session.commit()

    expired_dl = client.get(
        f"/api/scheduled-exports/jobs/{job['id']}/download?token={job['signed_token']}",
        headers=adm_hdr,
    )
    assert expired_dl.status_code == 410

    detail_after = client.get(f"/api/scheduled-exports/jobs/{job['id']}", headers=adm_hdr).get_json()["data"]
    assert detail_after["status"] == "EXPIRED"


def test_all_five_datasets_formats_due_runner_and_history(exports_app):
    with exports_app.app_context():
        _, _, adm_id = _seed_operational_data()

    client = exports_app.test_client()
    adm_hdr = {"X-User-Id": str(adm_id)}

    # GST_REVENUE in JSON -> verifies 1180.00 = 1000.00 taxable + 90.00 CGST + 90.00 SGST
    gst_run = client.post(
        "/api/scheduled-exports/jobs/run",
        headers=adm_hdr,
        json={
            "dataset_key": "GST_REVENUE",
            "output_format": "JSON",
            "filter_params": {
                "payment_status": "COMPLETED",
                "start_date": "2024-01-15",
                "end_date": "2024-01-15",
            },
            "include_content": True,
        },
    )
    assert gst_run.status_code == 201
    gst_payload = json.loads(gst_run.get_json()["data"]["content_body"])
    assert gst_payload["summary"]["gross_revenue_inr"] == "1180.00"
    assert gst_payload["summary"]["total_taxable_inr"] == "1000.00"
    assert gst_payload["summary"]["total_cgst_inr"] == "90.00"
    assert gst_payload["summary"]["total_sgst_inr"] == "90.00"
    assert gst_payload["summary"]["total_gst_inr"] == "180.00"

    # PARTS_VALUATION in JSON -> 5 * 2000 = 10000 base + 1800 GST = 11800 gross
    parts_run = client.post(
        "/api/scheduled-exports/jobs/run",
        headers=adm_hdr,
        json={
            "dataset_key": "PARTS_VALUATION",
            "output_format": "JSON",
            "filter_params": {"category": "AC_ELECTRONICS", "oem_only": True, "low_stock_only": True},
            "include_content": True,
        },
    )
    assert parts_run.status_code == 201
    parts_payload = json.loads(parts_run.get_json()["data"]["content_body"])
    assert parts_payload["summary"]["total_base_valuation_inr"] == "10000.00"
    assert parts_payload["summary"]["total_gst_valuation_inr"] == "1800.00"
    assert parts_payload["summary"]["total_gross_valuation_inr"] == "11800.00"

    # TECH_PRODUCTIVITY & WARRANTY_CLAIMS in EXECUTIVE_SUMMARY
    tech_run = client.post(
        "/api/scheduled-exports/jobs/run",
        headers=adm_hdr,
        json={
            "dataset_key": "TECH_PRODUCTIVITY",
            "output_format": "EXECUTIVE_SUMMARY",
            "filter_params": {"area": "Benz Circle"},
            "include_content": True,
        },
    )
    assert tech_run.status_code == 201
    assert "FIXCONNECT EXECUTIVE BRIEFING :: TECH_PRODUCTIVITY" in tech_run.get_json()["data"]["content_body"]
    assert "Suresh Kumar" in tech_run.get_json()["data"]["content_body"]

    war_run = client.post(
        "/api/scheduled-exports/jobs/run",
        headers=adm_hdr,
        json={
            "dataset_key": "WARRANTY_CLAIMS",
            "output_format": "EXECUTIVE_SUMMARY",
            "filter_params": {"start_date": "2024-01-15", "end_date": "2024-01-15"},
            "include_content": True,
        },
    )
    assert war_run.status_code == 201
    assert "Coverage Rate Pct: 100.0" in war_run.get_json()["data"]["content_body"]

    # Create a due schedule and execute run-due
    flt = client.post(
        "/api/scheduled-exports/filters",
        headers=adm_hdr,
        json={"filter_code": "PARTS_LOW_STOCK", "name": "Low Stock Parts", "dataset_key": "PARTS_VALUATION"},
    ).get_json()["data"]
    sch = client.post(
        "/api/scheduled-exports/schedules",
        headers=adm_hdr,
        json={
            "schedule_ref": "WEEKLY_PARTS_BRIEF",
            "name": "Weekly Parts Briefing",
            "filter_id": flt["id"],
            "cadence": "WEEKLY_MON",
            "output_format": "EXECUTIVE_SUMMARY",
            "recipients": "inventory@fixconnect.in",
        },
    ).get_json()["data"]

    with exports_app.app_context():
        db_sch = db.session.get(ScheduledBriefingJob, sch["id"])
        db_sch.next_run_at = datetime.utcnow() - timedelta(minutes=1)
        db.session.commit()

    due_res = client.post("/api/scheduled-exports/schedules/run-due", headers=adm_hdr).get_json()["data"]
    assert due_res["executed_count"] == 1

    # History, overview, and datasets catalog
    hist = client.get("/api/scheduled-exports/jobs/history", headers=adm_hdr).get_json()["data"]
    assert hist["count"] == 5

    overview = client.get("/api/scheduled-exports/overview", headers=adm_hdr).get_json()["data"]
    assert overview["total_filters"] == 1
    assert overview["active_schedules"] == 1
    assert overview["ready_jobs"] == 5

    catalog = client.get("/api/scheduled-exports/datasets", headers=adm_hdr).get_json()["data"]
    assert "BOOKINGS_LEDGER" in catalog["dataset_keys"]
