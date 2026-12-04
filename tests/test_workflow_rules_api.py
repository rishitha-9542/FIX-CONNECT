"""
API integration & RBAC tests for Workflow Rules & Automation Engine (/api/workflow-rules/*).
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
import backend.domains.workflow_rules.models  # noqa: F401
from backend.domains.workflow_rules.models import WorkflowRuleDefinition
from backend.domains.workflow_rules.routes import workflow_rules_bp


@pytest.fixture()
def wfl_app():
    app = create_app("testing")
    if 'workflow_rules' not in app.blueprints:
        app.register_blueprint(workflow_rules_bp)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_users():
    cust = User(email="wfl.cust@fixconnect.test", phone="9080000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    tech = User(email="wfl.tech@fixconnect.test", phone="9080000002", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    adm = User(email="wfl.adm@fixconnect.test", phone="9080000003", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, tech, adm])
    db.session.commit()
    return cust.id, tech.id, adm.id


def test_workflow_rules_rbac_and_crud(wfl_app):
    with wfl_app.app_context():
        cust_id, tech_id, adm_id = _seed_users()

    client = wfl_app.test_client()

    # Unauthenticated & non-admin roles blocked
    assert client.get("/api/workflow-rules").status_code == 401
    assert client.get("/api/workflow-rules", headers={"X-User-Id": str(cust_id)}).status_code == 403
    assert client.post(
        "/api/workflow-rules/simulate",
        headers={"X-User-Id": str(tech_id)},
        json={"trigger_event": "BOOKING_CREATED", "entity_ref": "BKG-1", "payload": {}},
    ).status_code == 403

    # Create rule
    create_resp = client.post(
        "/api/workflow-rules",
        headers={"X-User-Id": str(adm_id)},
        json={
            "rule_code": "WFL-VJA-AC-PRIORITY",
            "name": "Vijayawada AC Emergency Routing",
            "trigger_event": "BOOKING_CREATED",
            "priority": 10,
            "condition_tree": [
                {"field": "booking.city", "op": "eq", "value": "Vijayawada"},
                {"field": "booking.estimated_value", "op": "gte", "value": 1500},
            ],
            "action_steps": [
                {"action_type": "ASSIGN_PRIORITY_TECH", "delay_minutes": 0, "params": {"min_rating": 4.7}},
                {"action_type": "SEND_NOTIFICATION", "delay_minutes": 5, "params": {"channel": "OPS"}},
            ],
            "stop_on_match": True,
        },
    )
    assert create_resp.status_code == 201
    rule = create_resp.get_json()["data"]
    rule_id = rule["id"]
    assert rule["rule_code"] == "WFL-VJA-AC-PRIORITY"
    assert rule["execution_count"] == 0

    # Duplicate rule_code -> 409
    dup_resp = client.post(
        "/api/workflow-rules",
        headers={"X-User-Id": str(adm_id)},
        json={
            "rule_code": "WFL-VJA-AC-PRIORITY",
            "name": "Duplicate",
            "trigger_event": "BOOKING_CREATED",
            "condition_tree": [],
            "action_steps": [{"action_type": "TAG_ENTITY"}],
        },
    )
    assert dup_resp.status_code == 409

    # Update & toggle active
    upd_resp = client.put(
        f"/api/workflow-rules/{rule_id}",
        headers={"X-User-Id": str(adm_id)},
        json={"priority": 5, "name": "Vijayawada AC Priority Routing"},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.get_json()["data"]["priority"] == 5

    tog_resp = client.post(f"/api/workflow-rules/{rule_id}/toggle", headers={"X-User-Id": str(adm_id)})
    assert tog_resp.status_code == 200
    assert tog_resp.get_json()["data"]["active"] is False

    tog_on = client.post(
        f"/api/workflow-rules/{rule_id}/toggle",
        headers={"X-User-Id": str(adm_id)},
        json={"active": True},
    )
    assert tog_on.status_code == 200
    assert tog_on.get_json()["data"]["active"] is True

    # Delete rule
    del_resp = client.delete(f"/api/workflow-rules/{rule_id}", headers={"X-User-Id": str(adm_id)})
    assert del_resp.status_code == 200
    assert client.get(f"/api/workflow-rules/{rule_id}", headers={"X-User-Id": str(adm_id)}).status_code == 404


def test_simulate_dry_run_vs_live_dispatch_and_audit_runs(wfl_app):
    with wfl_app.app_context():
        _, _, adm_id = _seed_users()

    client = wfl_app.test_client()
    headers = {"X-User-Id": str(adm_id)}

    # Rule 1 (priority 10, dry_run_only=True, stop_on_match=False)
    r1 = client.post(
        "/api/workflow-rules",
        headers=headers,
        json={
            "rule_code": "WFL-SHADOW-AUDIT",
            "name": "Shadow Monitor High Estimates",
            "trigger_event": "ESTIMATE_SUBMITTED",
            "priority": 10,
            "dry_run_only": True,
            "stop_on_match": False,
            "condition_tree": [{"field": "estimate.total_amount", "op": "gt", "value": 5000}],
            "action_steps": [{"action_type": "FLAG_ADMIN_REVIEW", "delay_minutes": 0, "params": {"severity": "MEDIUM"}}],
        },
    )
    assert r1.status_code == 201
    r1_id = r1.get_json()["data"]["id"]

    # Rule 2 (priority 20, live, stop_on_match=True)
    r2 = client.post(
        "/api/workflow-rules",
        headers=headers,
        json={
            "rule_code": "WFL-ESCALATE-VIP",
            "name": "Escalate High Value Estimate",
            "trigger_event": "ESTIMATE_SUBMITTED",
            "priority": 20,
            "dry_run_only": False,
            "stop_on_match": True,
            "condition_tree": [
                {"field": "estimate.total_amount", "op": "gte", "value": 5000},
                {"field": "booking.city", "op": "in", "value": ["Vijayawada", "Guntur"]},
            ],
            "action_steps": [
                {"action_type": "CREATE_ESCALATION_TICKET", "delay_minutes": 0, "params": {"team": "QA"}},
                {"action_type": "SEND_NOTIFICATION", "delay_minutes": 10, "params": {"channel": "ADMIN"}},
            ],
        },
    )
    assert r2.status_code == 201
    r2_id = r2.get_json()["data"]["id"]

    # Rule 3 (priority 30, blocked by Rule 2 stop_on_match)
    r3 = client.post(
        "/api/workflow-rules",
        headers=headers,
        json={
            "rule_code": "WFL-FALLBACK-TAG",
            "name": "Fallback Estimate Tag",
            "trigger_event": "ESTIMATE_SUBMITTED",
            "priority": 30,
            "condition_tree": [],
            "action_steps": [{"action_type": "TAG_ENTITY", "delay_minutes": 0, "params": {"tag": "ESTIMATED"}}],
        },
    )
    assert r3.status_code == 201
    r3_id = r3.get_json()["data"]["id"]

    event_body = {
        "trigger_event": "ESTIMATE_SUBMITTED",
        "entity_ref": "EST-2026-881",
        "payload": {
            "estimate": {"total_amount": 6800},
            "booking": {"city": "Vijayawada"},
        },
    }

    # 1) Simulate dry-run -> matches r1 & r2, stops at r2, NO execution_count increments
    sim_resp = client.post("/api/workflow-rules/simulate", headers=headers, json=event_body)
    assert sim_resp.status_code == 200
    sim_data = sim_resp.get_json()["data"]
    assert sim_data["dry_run"] is True
    assert sim_data["evaluated_count"] == 2
    assert sim_data["matched_count"] == 2
    assert sim_data["executed_count"] == 0
    assert sim_data["stopped_early"] is True
    assert sim_data["stopped_by_rule_code"] == "WFL-ESCALATE-VIP"
    assert [m["rule_code"] for m in sim_data["matched_rules"]] == ["WFL-SHADOW-AUDIT", "WFL-ESCALATE-VIP"]

    with wfl_app.app_context():
        assert db.session.get(WorkflowRuleDefinition, r1_id).execution_count == 0
        assert db.session.get(WorkflowRuleDefinition, r2_id).execution_count == 0
        assert db.session.get(WorkflowRuleDefinition, r3_id).execution_count == 0

    # 2) Dispatch live -> r1 stays DRY_RUN_MATCHED (no increment), r2 EXECUTED (increments to 1), r3 skipped due to stop_on_match
    disp_resp = client.post("/api/workflow-rules/dispatch", headers=headers, json=event_body)
    assert disp_resp.status_code == 201
    disp_data = disp_resp.get_json()["data"]
    assert disp_data["dry_run"] is False
    assert disp_data["matched_count"] == 2
    assert disp_data["executed_count"] == 1
    assert disp_data["stopped_by_rule_code"] == "WFL-ESCALATE-VIP"

    with wfl_app.app_context():
        assert db.session.get(WorkflowRuleDefinition, r1_id).execution_count == 0
        assert db.session.get(WorkflowRuleDefinition, r2_id).execution_count == 1
        assert db.session.get(WorkflowRuleDefinition, r3_id).execution_count == 0

    # 3) Low-value Tenali payload misses r1 & r2 (SKIPPED_CONDITION) and triggers unconditional fallback r3
    miss_resp = client.post(
        "/api/workflow-rules/dispatch",
        headers=headers,
        json={
            "trigger_event": "ESTIMATE_SUBMITTED",
            "entity_ref": "EST-2026-882",
            "payload": {"estimate": {"total_amount": 400}, "booking": {"city": "Tenali"}},
        },
    )
    assert miss_resp.status_code == 201
    miss_data = miss_resp.get_json()["data"]
    assert miss_data["evaluated_count"] == 3
    assert miss_data["matched_count"] == 1
    assert miss_data["executed_count"] == 1
    assert miss_data["matched_rules"][0]["rule_code"] == "WFL-FALLBACK-TAG"

    # 4) Verify /runs audit trail filtering
    runs_exec = client.get("/api/workflow-rules/runs?status=EXECUTED", headers=headers)
    assert runs_exec.status_code == 200
    assert runs_exec.get_json()["data"]["count"] == 2
    assert {r["rule_code"] for r in runs_exec.get_json()["data"]["runs"]} == {
        "WFL-ESCALATE-VIP",
        "WFL-FALLBACK-TAG",
    }

    runs_skipped = client.get("/api/workflow-rules/runs?status=SKIPPED_CONDITION", headers=headers)
    assert runs_skipped.status_code == 200
    assert runs_skipped.get_json()["data"]["count"] == 2

    runs_dry = client.get("/api/workflow-rules/runs?dry_run=true", headers=headers)
    assert runs_dry.status_code == 200
    assert runs_dry.get_json()["data"]["count"] == 4  # 2 from simulate + 2 evaluations of dry_run_only rule r1

    runs_dry_matched = client.get("/api/workflow-rules/runs?status=DRY_RUN_MATCHED", headers=headers)
    assert runs_dry_matched.status_code == 200
    assert runs_dry_matched.get_json()["data"]["count"] == 3  # 2 from simulate + 1 dry_run_only match during dispatch
