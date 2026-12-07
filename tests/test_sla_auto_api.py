"""
API integration & RBAC tests for SLA Policy Automation (/api/sla-automation/*).
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
from backend.models.ops_monitoring import SLAMonitorIncident
import backend.domains.sla_automation.models  # noqa: F401
from backend.domains.sla_automation.routes import sla_automation_bp


@pytest.fixture()
def sla_app():
    app = create_app("testing")
    if "sla_automation" not in app.blueprints:
        app.register_blueprint(sla_automation_bp)

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_users():
    cust = User(email="sla.cust@fixconnect.test", phone="9070000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech = User(email="sla.tech@fixconnect.test", phone="9070000002", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    adm = User(email="sla.adm@fixconnect.test", phone="9070000003", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, tech, adm])
    db.session.commit()
    return cust.id, tech.id, adm.id


def test_rbac_blocks_non_admins(sla_app):
    with sla_app.app_context():
        cust_id, tech_id, _ = _seed_users()

    client = sla_app.test_client()

    assert client.get("/api/sla-automation/rules").status_code == 401
    assert client.get("/api/sla-automation/rules", headers={"X-User-Id": str(cust_id)}).status_code == 403
    assert client.get("/api/sla-automation/rules", headers={"X-User-Id": str(tech_id)}).status_code == 403
    assert client.post("/api/sla-automation/evaluate", headers={"X-User-Id": str(cust_id)}, json={}).status_code == 403
    assert client.get("/api/sla-automation/analytics/compliance", headers={"X-User-Id": str(tech_id)}).status_code == 403


def test_rule_crud_validation_and_specificity_evaluation(sla_app):
    with sla_app.app_context():
        _, _, adm_id = _seed_users()

    client = sla_app.test_client()
    adm_hdr = {"X-User-Id": str(adm_id)}

    # Invalid threshold ladder (warn >= breach) rejected
    bad_rule = client.post(
        "/api/sla-automation/rules",
        headers=adm_hdr,
        json={
            "rule_code": "BAD_LADDER",
            "name": "Invalid Threshold Ladder",
            "metric_type": "ARRIVAL_DELAY_MIN",
            "warn_threshold": 20,
            "breach_threshold": 20,
            "critical_threshold": 40,
            "escalation_target_role": "HUB_SUPERVISOR",
        },
    )
    assert bad_rule.status_code == 400

    # Create global fallback rule
    r_global = client.post(
        "/api/sla-automation/rules",
        headers=adm_hdr,
        json={
            "rule_code": "ALL_ARRIVAL_SLA",
            "name": "Global Arrival SLA",
            "metric_type": "ARRIVAL_DELAY_MIN",
            "city_scope": "ALL",
            "appliance_category_scope": "ALL",
            "warn_threshold": 15,
            "breach_threshold": 30,
            "critical_threshold": 45,
            "escalation_target_role": "HUB_SUPERVISOR",
            "auto_voucher_inr": 50.0,
            "cooldown_minutes": 30,
        },
    )
    assert r_global.status_code == 201
    global_id = r_global.get_json()["data"]["id"]

    # Duplicate rule_code rejected
    dup = client.post(
        "/api/sla-automation/rules",
        headers=adm_hdr,
        json={
            "rule_code": "ALL_ARRIVAL_SLA",
            "name": "Dup Rule",
            "metric_type": "ARRIVAL_DELAY_MIN",
            "warn_threshold": 10,
            "breach_threshold": 20,
            "critical_threshold": 30,
            "escalation_target_role": "OPS_MANAGER",
        },
    )
    assert dup.status_code == 409

    # Create city + appliance specific rule
    r_vjw = client.post(
        "/api/sla-automation/rules",
        headers=adm_hdr,
        json={
            "rule_code": "VJW_AC_ARRIVAL_SLA",
            "name": "Vijayawada AC Arrival SLA",
            "metric_type": "ARRIVAL_DELAY_MIN",
            "city_scope": "Vijayawada",
            "appliance_category_scope": "AC",
            "warn_threshold": 10,
            "breach_threshold": 20,
            "critical_threshold": 35,
            "escalation_target_role": "ONCALL_LEAD",
            "auto_voucher_inr": 100.0,
            "cooldown_minutes": 30,
        },
    )
    assert r_vjw.status_code == 201
    vjw_id = r_vjw.get_json()["data"]["id"]

    # Update global rule cooldown
    upd = client.put(
        f"/api/sla-automation/rules/{global_id}",
        headers=adm_hdr,
        json={"cooldown_minutes": 45},
    )
    assert upd.status_code == 200
    assert upd.get_json()["data"]["cooldown_minutes"] == 45

    # Observation within SLA (below warn=10) -> no escalation created
    ok_eval = client.post(
        "/api/sla-automation/evaluate",
        headers=adm_hdr,
        json={
            "metric_type": "ARRIVAL_DELAY_MIN",
            "booking_id": "BK-5001",
            "observed_value": 5,
            "city": "Vijayawada",
            "appliance_category": "AC",
        },
    )
    assert ok_eval.status_code == 200
    assert ok_eval.get_json()["data"]["breached"] is False

    # L1_WARN on Vijayawada AC -> matches VJW_AC_ARRIVAL_SLA
    warn_eval = client.post(
        "/api/sla-automation/evaluate",
        headers=adm_hdr,
        json={
            "metric_type": "ARRIVAL_DELAY_MIN",
            "booking_id": "BK-5002",
            "technician_id": 12,
            "observed_value": 12,
            "city": "Vijayawada",
            "appliance_category": "AC",
        },
    )
    assert warn_eval.status_code == 201
    warn_data = warn_eval.get_json()["data"]
    assert warn_data["rule"]["id"] == vjw_id
    assert warn_data["escalation"]["tier_triggered"] == "L1_WARN"
    assert warn_data["escalation"]["auto_voucher_issued_inr"] == 0.0

    # Same tier within cooldown -> deduplicated (200)
    dedup_eval = client.post(
        "/api/sla-automation/evaluate",
        headers=adm_hdr,
        json={
            "metric_type": "ARRIVAL_DELAY_MIN",
            "booking_id": "BK-5002",
            "observed_value": 14,
            "city": "Vijayawada",
            "appliance_category": "AC",
        },
    )
    assert dedup_eval.status_code == 200
    assert dedup_eval.get_json()["data"]["deduplicated"] is True

    # Higher tier (L3_CRITICAL_PAGE) within cooldown -> tier upgrade bypasses cooldown (201)
    crit_eval = client.post(
        "/api/sla-automation/evaluate",
        headers=adm_hdr,
        json={
            "metric_type": "ARRIVAL_DELAY_MIN",
            "booking_id": "BK-5002",
            "observed_value": 40,
            "city": "Vijayawada",
            "appliance_category": "AC",
        },
    )
    assert crit_eval.status_code == 201
    crit_data = crit_eval.get_json()["data"]
    assert crit_data["tier_upgraded"] is True
    assert crit_data["escalation"]["tier_triggered"] == "L3_CRITICAL_PAGE"
    assert crit_data["escalation"]["target_channel"] == "ONCALL_PAGER"
    assert crit_data["escalation"]["auto_voucher_issued_inr"] == 150.0  # 1.5x of 100.00

    # Deactivating specific rule falls back to global rule
    tog = client.post(f"/api/sla-automation/rules/{vjw_id}/toggle", headers=adm_hdr, json={})
    assert tog.status_code == 200
    assert tog.get_json()["data"]["active"] is False

    fallback_eval = client.post(
        "/api/sla-automation/evaluate",
        headers=adm_hdr,
        json={
            "metric_type": "ARRIVAL_DELAY_MIN",
            "booking_id": "BK-5003",
            "observed_value": 31,
            "city": "Vijayawada",
            "appliance_category": "AC",
        },
    )
    assert fallback_eval.status_code == 201
    assert fallback_eval.get_json()["data"]["rule"]["id"] == global_id
    assert fallback_eval.get_json()["data"]["escalation"]["tier_triggered"] == "L2_BREACH"


def test_escalation_triage_waiver_rollback_and_compliance_analytics(sla_app):
    with sla_app.app_context():
        _, _, adm_id = _seed_users()

    client = sla_app.test_client()
    adm_hdr = {"X-User-Id": str(adm_id)}

    client.post(
        "/api/sla-automation/rules",
        headers=adm_hdr,
        json={
            "rule_code": "REPAIR_DUR_SLA",
            "name": "Repair Duration SLA",
            "metric_type": "REPAIR_DURATION_HRS",
            "warn_threshold": 4,
            "breach_threshold": 6,
            "critical_threshold": 10,
            "escalation_target_role": "DIRECTOR",
            "auto_voucher_inr": 120.0,
        },
    )

    ev1 = client.post(
        "/api/sla-automation/evaluate",
        headers=adm_hdr,
        json={"metric_type": "REPAIR_DURATION_HRS", "booking_id": "BK-7001", "observed_value": 7.5},
    ).get_json()["data"]["escalation"]
    ev2 = client.post(
        "/api/sla-automation/evaluate",
        headers=adm_hdr,
        json={"metric_type": "REPAIR_DURATION_HRS", "booking_id": "BK-7002", "observed_value": 12.0},
    ).get_json()["data"]["escalation"]

    # Acknowledge ev1 then waive it
    ack = client.post(
        f"/api/sla-automation/escalations/{ev1['id']}/acknowledge",
        headers=adm_hdr,
        json={"notes": "Supervisor reviewing OEM spare part transit"},
    )
    assert ack.status_code == 200
    assert ack.get_json()["data"]["status"] == "ACKNOWLEDGED"

    waive_res = client.post(
        f"/api/sla-automation/escalations/{ev1['id']}/waive",
        headers=adm_hdr,
        json={
            "reason_code": "PARTS_OEM_DELAY",
            "justification": "Verified carrier tracking delay on compressor coil delivery",
        },
    )
    assert waive_res.status_code == 201
    waiver_id = waive_res.get_json()["data"]["waiver"]["id"]
    assert waive_res.get_json()["data"]["escalation"]["status"] == "WAIVED"

    # Compliance analytics: 2 total events, 1 waived -> 1 effective breach -> 50.0% compliance
    comp1 = client.get("/api/sla-automation/analytics/compliance", headers=adm_hdr).get_json()["data"]["compliance"]
    assert comp1["effective_breaches"] == 1
    assert comp1["waived_breaches"] == 1
    assert comp1["compliance_pct"] == 50.0
    assert comp1["voucher_liability_inr"] == 180.0  # only ev2 (1.5 * 120)

    # Rollback waiver -> restores ev1 to ACKNOWLEDGED, compliance drops to 0.0%
    rb = client.post(
        f"/api/sla-automation/waivers/{waiver_id}/rollback",
        headers=adm_hdr,
        json={"rollback_reason": "Audit found spare part was in local hub"},
    )
    assert rb.status_code == 200
    assert rb.get_json()["data"]["restored_status"] == "ACKNOWLEDGED"
    assert rb.get_json()["data"]["escalation"]["status"] == "ACKNOWLEDGED"

    comp2 = client.get("/api/sla-automation/analytics/compliance", headers=adm_hdr).get_json()["data"]["compliance"]
    assert comp2["effective_breaches"] == 2
    assert comp2["waived_breaches"] == 0
    assert comp2["compliance_pct"] == 0.0
    assert comp2["voucher_liability_inr"] == 300.0

    # Resolve ev2, then ensure resolved escalation cannot be waived (409)
    res_ev2 = client.post(
        f"/api/sla-automation/escalations/{ev2['id']}/resolve",
        headers=adm_hdr,
        json={"notes": "Repair completed and customer compensated"},
    )
    assert res_ev2.status_code == 200
    assert res_ev2.get_json()["data"]["status"] == "RESOLVED"

    bad_waive = client.post(
        f"/api/sla-automation/escalations/{ev2['id']}/waive",
        headers=adm_hdr,
        json={"reason_code": "EXTREME_WEATHER", "justification": "Attempting late waiver after resolution"},
    )
    assert bad_waive.status_code == 409


def test_sync_from_monitor_incidents_integration(sla_app):
    with sla_app.app_context():
        _, _, adm_id = _seed_users()
        inc1 = SLAMonitorIncident(
            id="SLA-TEST0001",
            booking_id="BK-9101",
            technician_id=4,
            customer_id=1,
            breach_type="LATE_ARRIVAL_30M",
            delay_minutes=38,
            is_sla_breach=True,
            penalty_applied=3,
            voucher_amount=50.00,
            reason="Heavy highway gridlock",
            status="COMPENSATED",
        )
        inc2 = SLAMonitorIncident(
            id="SLA-TEST0002",
            booking_id="BK-9102",
            technician_id=5,
            customer_id=2,
            breach_type="ON_TIME_MINOR_DELAY",
            delay_minutes=8,
            is_sla_breach=False,
            penalty_applied=0,
            voucher_amount=0.00,
            reason="Minor delay",
            status="LOGGED",
        )
        db.session.add_all([inc1, inc2])
        db.session.commit()

    client = sla_app.test_client()
    adm_hdr = {"X-User-Id": str(adm_id)}

    client.post(
        "/api/sla-automation/rules",
        headers=adm_hdr,
        json={
            "rule_code": "MONITOR_SYNC_ARRIVAL",
            "name": "Monitor Sync Arrival SLA",
            "metric_type": "ARRIVAL_DELAY_MIN",
            "warn_threshold": 15,
            "breach_threshold": 30,
            "critical_threshold": 45,
            "escalation_target_role": "OPS_MANAGER",
            "auto_voucher_inr": 60.0,
        },
    )

    sync1 = client.post("/api/sla-automation/sync-monitor-incidents", headers=adm_hdr, json={"limit": 20})
    assert sync1.status_code == 200
    s1 = sync1.get_json()["data"]
    assert s1["incidents_scanned"] == 2
    assert s1["escalations_created"] == 1
    assert s1["within_sla"] == 1
    assert s1["events"][0]["booking_id"] == "BK-9101"
    assert s1["events"][0]["tier_triggered"] == "L2_BREACH"

    # Re-running sync is idempotent via cooldown deduplication
    sync2 = client.post("/api/sla-automation/sync-monitor-incidents", headers=adm_hdr, json={"limit": 20})
    assert sync2.status_code == 200
    s2 = sync2.get_json()["data"]
    assert s2["escalations_created"] == 0
    assert s2["deduplicated"] == 1

    analytics = client.get("/api/sla-automation/analytics/compliance", headers=adm_hdr).get_json()["data"]
    assert analytics["monitor_incidents_summary"]["total_incidents"] == 2
    assert analytics["monitor_incidents_summary"]["breach_incidents"] == 1
