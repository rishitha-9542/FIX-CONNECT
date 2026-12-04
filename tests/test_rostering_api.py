"""
API integration, RBAC & IDOR tests for Workforce Rostering (/api/workforce-rostering/*).
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
import backend.domains.workforce_rostering.models  # noqa: F401
from backend.domains.workforce_rostering.routes import workforce_rostering_bp


@pytest.fixture()
def rostering_app():
    app = create_app("testing")
    if "workforce_rostering" not in app.blueprints:
        app.register_blueprint(workforce_rostering_bp)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_rostering_users():
    cust = User(email="wf.cust@fixconnect.test", phone="9080000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    t1 = User(email="wf.tech1@fixconnect.test", phone="9080000002", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    t2 = User(email="wf.tech2@fixconnect.test", phone="9080000003", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    t3 = User(email="wf.tech3@fixconnect.test", phone="9080000004", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    adm = User(email="wf.adm@fixconnect.test", phone="9080000005", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([cust, t1, t2, t3, adm])
    db.session.commit()
    return cust.id, t1.id, t2.id, t3.id, adm.id


def test_shift_lifecycle_ap_holiday_multiplier_and_rbac_idor(rostering_app):
    with rostering_app.app_context():
        cust_id, t1_id, t2_id, _t3_id, adm_id = _seed_rostering_users()

    client = rostering_app.test_client()

    # Unauthenticated and customer access blocked
    assert client.get("/api/workforce-rostering/shifts").status_code == 401
    assert client.get("/api/workforce-rostering/shifts", headers={"X-User-Id": str(cust_id)}).status_code == 403
    assert client.get("/api/workforce-rostering/holidays", headers={"X-User-Id": str(cust_id)}).status_code == 403

    # Technician cannot create shifts (admin only)
    assert (
        client.post(
            "/api/workforce-rostering/shifts",
            headers={"X-User-Id": str(t1_id)},
            json={"technician_id": t1_id, "shift_date": "2026-03-20", "slot": "MORNING", "zone_code": "Circle I"},
        ).status_code
        == 403
    )

    # Admin schedules Tech 1 on Ugadi AP holiday (2026-03-20) EMERGENCY_STANDBY -> 2.5x OT
    create_resp = client.post(
        "/api/workforce-rostering/shifts",
        headers={"X-User-Id": str(adm_id)},
        json={
            "technician_id": t1_id,
            "shift_date": "2026-03-20",
            "slot": "EMERGENCY_STANDBY",
            "zone_code": "Circle I",
        },
    )
    assert create_resp.status_code == 201
    shift = create_resp.get_json()["data"]
    assert shift["is_holiday_shift"] is True
    assert shift["overtime_multiplier"] == 2.5
    assert shift["holiday_name"] == "Ugadi (Telugu New Year)"
    shift_id = shift["id"]

    # Duplicate slot assignment blocked with 409
    assert (
        client.post(
            "/api/workforce-rostering/shifts",
            headers={"X-User-Id": str(adm_id)},
            json={
                "technician_id": t1_id,
                "shift_date": "2026-03-20",
                "slot": "EMERGENCY_STANDBY",
                "zone_code": "Circle I",
            },
        ).status_code
        == 409
    )

    # IDOR: Tech 2 cannot view or mutate Tech 1's shift
    assert (
        client.get(
            f"/api/workforce-rostering/shifts?technician_id={t1_id}",
            headers={"X-User-Id": str(t2_id)},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/workforce-rostering/shifts/{shift_id}/check-in",
            headers={"X-User-Id": str(t2_id)},
        ).status_code
        == 403
    )

    # Cannot complete before checking in
    assert (
        client.post(
            f"/api/workforce-rostering/shifts/{shift_id}/complete",
            headers={"X-User-Id": str(t1_id)},
        ).status_code
        == 409
    )

    # Tech 1 checks in and completes
    ci_resp = client.post(
        f"/api/workforce-rostering/shifts/{shift_id}/check-in",
        headers={"X-User-Id": str(t1_id)},
    )
    assert ci_resp.status_code == 200
    assert ci_resp.get_json()["data"]["status"] == "CHECKED_IN"
    assert ci_resp.get_json()["data"]["checked_in_at"] is not None

    comp_resp = client.post(
        f"/api/workforce-rostering/shifts/{shift_id}/complete",
        headers={"X-User-Id": str(t1_id)},
    )
    assert comp_resp.status_code == 200
    assert comp_resp.get_json()["data"]["status"] == "COMPLETED"

    # Completed shift cannot be cancelled
    assert (
        client.post(
            f"/api/workforce-rostering/shifts/{shift_id}/cancel",
            headers={"X-User-Id": str(adm_id)},
        ).status_code
        == 409
    )

    # Coverage endpoint shows AP holiday and Circle I active shift
    cov_resp = client.get(
        "/api/workforce-rostering/coverage?date=2026-03-20",
        headers={"X-User-Id": str(adm_id)},
    )
    assert cov_resp.status_code == 200
    cov = cov_resp.get_json()["data"]
    assert cov["is_ap_holiday"] is True
    assert cov["zone_slot_matrix"]["Circle I"]["EMERGENCY_STANDBY"] == 1
    assert "Circle II" in cov["understaffed_zones"]


def test_leave_compoff_workflow_and_shift_autocancel(rostering_app):
    with rostering_app.app_context():
        _cust_id, t1_id, t2_id, _t3_id, adm_id = _seed_rostering_users()

    client = rostering_app.test_client()

    # Cannot redeem comp-off when balance is 0
    assert (
        client.post(
            "/api/workforce-rostering/leave",
            headers={"X-User-Id": str(t1_id)},
            json={
                "request_type": "COMP_OFF_REDEEM",
                "start_date": "2026-04-10",
                "end_date": "2026-04-10",
                "hours_or_days": 1.0,
                "reason": "Redeeming earned holiday credit",
            },
        ).status_code
        == 409
    )

    # IDOR: Tech 1 cannot submit leave on behalf of Tech 2
    assert (
        client.post(
            "/api/workforce-rostering/leave",
            headers={"X-User-Id": str(t1_id)},
            json={
                "technician_id": t2_id,
                "request_type": "CASUAL_LEAVE",
                "start_date": "2026-04-12",
                "end_date": "2026-04-12",
                "reason": "Testing IDOR block",
            },
        ).status_code
        == 403
    )

    # Tech 1 submits COMP_OFF_EARNED for 2.0 days
    earned_resp = client.post(
        "/api/workforce-rostering/leave",
        headers={"X-User-Id": str(t1_id)},
        json={
            "request_type": "COMP_OFF_EARNED",
            "start_date": "2026-03-20",
            "end_date": "2026-03-21",
            "hours_or_days": 2.0,
            "reason": "Worked Ugadi and weekend standby shifts",
        },
    )
    assert earned_resp.status_code == 201
    earned_id = earned_resp.get_json()["data"]["id"]

    # Tech 1 cannot approve their own leave request
    assert (
        client.post(
            f"/api/workforce-rostering/leave/{earned_id}/review",
            headers={"X-User-Id": str(t1_id)},
            json={"decision": "APPROVE"},
        ).status_code
        == 403
    )

    # Admin approves COMP_OFF_EARNED
    rev_earned = client.post(
        f"/api/workforce-rostering/leave/{earned_id}/review",
        headers={"X-User-Id": str(adm_id)},
        json={"decision": "APPROVE"},
    )
    assert rev_earned.status_code == 200
    assert rev_earned.get_json()["data"]["status"] == "APPROVED"

    # IDOR: Tech 2 cannot view Tech 1's leave or balance
    assert (
        client.get(
            f"/api/workforce-rostering/leave?technician_id={t1_id}",
            headers={"X-User-Id": str(t2_id)},
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/workforce-rostering/leave/balance?technician_id={t1_id}",
            headers={"X-User-Id": str(t2_id)},
        ).status_code
        == 403
    )

    bal_resp = client.get("/api/workforce-rostering/leave/balance", headers={"X-User-Id": str(t1_id)})
    assert bal_resp.status_code == 200
    assert bal_resp.get_json()["data"]["available_comp_off"] == 2.0

    # Admin schedules a shift on 2026-04-10, then Tech 1 redeems comp-off for 2026-04-10
    s_resp = client.post(
        "/api/workforce-rostering/shifts",
        headers={"X-User-Id": str(adm_id)},
        json={"technician_id": t1_id, "shift_date": "2026-04-10", "slot": "MORNING", "zone_code": "Circle II"},
    )
    assert s_resp.status_code == 201
    shift_ref = s_resp.get_json()["data"]["shift_ref"]

    redeem_resp = client.post(
        "/api/workforce-rostering/leave",
        headers={"X-User-Id": str(t1_id)},
        json={
            "request_type": "COMP_OFF_REDEEM",
            "start_date": "2026-04-10",
            "end_date": "2026-04-10",
            "hours_or_days": 1.0,
            "reason": "Personal family day off",
        },
    )
    assert redeem_resp.status_code == 201
    redeem_id = redeem_resp.get_json()["data"]["id"]

    # Overlapping leave on same date blocked
    assert (
        client.post(
            "/api/workforce-rostering/leave",
            headers={"X-User-Id": str(t1_id)},
            json={
                "request_type": "CASUAL_LEAVE",
                "start_date": "2026-04-10",
                "end_date": "2026-04-10",
                "reason": "Duplicate leave date",
            },
        ).status_code
        == 409
    )

    # Admin approves redeem -> auto-cancels conflicting shift on 2026-04-10
    approve_redeem = client.post(
        f"/api/workforce-rostering/leave/{redeem_id}/review",
        headers={"X-User-Id": str(adm_id)},
        json={"decision": "APPROVE"},
    )
    assert approve_redeem.status_code == 200
    assert shift_ref in approve_redeem.get_json()["data"]["cancelled_shift_refs"]

    # Scheduling Tech 1 on approved leave date is now blocked (409)
    assert (
        client.post(
            "/api/workforce-rostering/shifts",
            headers={"X-User-Id": str(adm_id)},
            json={"technician_id": t1_id, "shift_date": "2026-04-10", "slot": "AFTERNOON", "zone_code": "Circle II"},
        ).status_code
        == 409
    )


def test_two_stage_shift_swap_workflow_and_idor(rostering_app):
    with rostering_app.app_context():
        _cust_id, t1_id, t2_id, t3_id, adm_id = _seed_rostering_users()

    client = rostering_app.test_client()

    # Schedule Tech 1 and Tech 3 on the same date/slot
    s1 = client.post(
        "/api/workforce-rostering/shifts",
        headers={"X-User-Id": str(adm_id)},
        json={"technician_id": t1_id, "shift_date": "2026-05-12", "slot": "MORNING", "zone_code": "Circle I"},
    ).get_json()["data"]
    client.post(
        "/api/workforce-rostering/shifts",
        headers={"X-User-Id": str(adm_id)},
        json={"technician_id": t3_id, "shift_date": "2026-05-12", "slot": "MORNING", "zone_code": "Circle III"},
    )

    # IDOR: Tech 2 cannot offer Tech 1's shift for swap
    assert (
        client.post(
            "/api/workforce-rostering/swaps",
            headers={"X-User-Id": str(t2_id)},
            json={"shift_id": s1["id"], "target_tech_id": t2_id, "reason": "Unauthorized offer"},
        ).status_code
        == 403
    )

    # Cannot swap to Tech 3 who already has MORNING shift on 2026-05-12
    assert (
        client.post(
            "/api/workforce-rostering/swaps",
            headers={"X-User-Id": str(t1_id)},
            json={"shift_id": s1["id"], "target_tech_id": t3_id, "reason": "Swap conflict test"},
        ).status_code
        == 409
    )

    # Tech 1 offers shift to Tech 2 -> PENDING_PEER, shift SWAP_PENDING
    sw_resp = client.post(
        "/api/workforce-rostering/swaps",
        headers={"X-User-Id": str(t1_id)},
        json={"shift_id": s1["id"], "target_tech_id": t2_id, "reason": "Medical appointment in morning"},
    )
    assert sw_resp.status_code == 201
    swap_id = sw_resp.get_json()["data"]["id"]
    assert sw_resp.get_json()["data"]["status"] == "PENDING_PEER"

    # IDOR: Tech 1 (requester) cannot self-accept swap; Tech 3 cannot respond
    assert (
        client.post(
            f"/api/workforce-rostering/swaps/{swap_id}/peer-respond",
            headers={"X-User-Id": str(t1_id)},
            json={"decision": "ACCEPT"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/workforce-rostering/swaps/{swap_id}/peer-respond",
            headers={"X-User-Id": str(t3_id)},
            json={"decision": "ACCEPT"},
        ).status_code
        == 403
    )

    # Admin cannot approve before peer accepts
    assert (
        client.post(
            f"/api/workforce-rostering/swaps/{swap_id}/admin-review",
            headers={"X-User-Id": str(adm_id)},
            json={"decision": "APPROVE"},
        ).status_code
        == 409
    )

    # Target peer Tech 2 accepts -> PENDING_ADMIN
    peer_resp = client.post(
        f"/api/workforce-rostering/swaps/{swap_id}/peer-respond",
        headers={"X-User-Id": str(t2_id)},
        json={"decision": "ACCEPT"},
    )
    assert peer_resp.status_code == 200
    assert peer_resp.get_json()["data"]["status"] == "PENDING_ADMIN"

    # Admin final approval -> APPROVED, shift reassigned to Tech 2 and restored to SCHEDULED
    adm_resp = client.post(
        f"/api/workforce-rostering/swaps/{swap_id}/admin-review",
        headers={"X-User-Id": str(adm_id)},
        json={"decision": "APPROVE"},
    )
    assert adm_resp.status_code == 200
    assert adm_resp.get_json()["data"]["status"] == "APPROVED"

    # Verify Tech 2 now owns the shift and Tech 1 no longer has it
    t2_shifts = client.get("/api/workforce-rostering/shifts", headers={"X-User-Id": str(t2_id)}).get_json()["data"]["shifts"]
    assert any(sh["id"] == s1["id"] and sh["status"] == "SCHEDULED" for sh in t2_shifts)
    t1_shifts = client.get("/api/workforce-rostering/shifts", headers={"X-User-Id": str(t1_id)}).get_json()["data"]["shifts"]
    assert not any(sh["id"] == s1["id"] for sh in t1_shifts)

    # Peer decline restores shift to SCHEDULED
    sw2 = client.post(
        "/api/workforce-rostering/swaps",
        headers={"X-User-Id": str(t2_id)},
        json={"shift_id": s1["id"], "target_tech_id": t1_id, "reason": "Return shift"},
    ).get_json()["data"]
    dec_resp = client.post(
        f"/api/workforce-rostering/swaps/{sw2['id']}/peer-respond",
        headers={"X-User-Id": str(t1_id)},
        json={"decision": "DECLINE"},
    )
    assert dec_resp.status_code == 200
    assert dec_resp.get_json()["data"]["status"] == "REJECTED"
    t2_shifts_after = client.get("/api/workforce-rostering/shifts", headers={"X-User-Id": str(t2_id)}).get_json()["data"]["shifts"]
    assert any(sh["id"] == s1["id"] and sh["status"] == "SCHEDULED" for sh in t2_shifts_after)
