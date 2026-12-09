"""
Tests for Live Video Triage REST API (/api/video-triage).
"""


def test_video_triage_prestage_dispatch_and_invariants(client, customer_headers, technician_headers):
    sess_resp = client.post(
        "/api/video-triage/sessions",
        headers=customer_headers,
        json={
            "appliance_type": "AC",
            "symptom_summary": "Indoor blower runs but outdoor compressor trips on E4",
        },
    )
    assert sess_resp.status_code == 201
    session = sess_resp.get_json()["data"]
    assert session["booking_fee_inr"] == 0.0
    assert session["status"] == "QUEUED"

    # RBAC: customer cannot submit technician triage verdict
    forbidden = client.post(
        f"/api/video-triage/sessions/{session['id']}/assess",
        headers=customer_headers,
        json={"probable_fault_code": "E4-CAP", "verdict": "DIY_SAFE_RESOLVED"},
    )
    assert forbidden.status_code == 403

    assess_resp = client.post(
        f"/api/video-triage/sessions/{session['id']}/assess",
        headers=technician_headers,
        json={
            "probable_fault_code": "E4-CAP",
            "verdict": "PARTS_PRE_STAGE_DISPATCH",
            "notes": "Run capacitor bulging observed on live video feed",
            "prestage_sku": "CAP-50UF-RUN",
            "prestage_qty": 1,
            "prestage_unit_inr": 620.0,
            "hub_code": "BLR-SOUTH",
        },
    )
    assert assess_resp.status_code == 201
    res = assess_resp.get_json()["data"]
    assert res["session"]["status"] == "ASSESSED"
    assert res["finding"]["inspection_cap_inr"] == 199.0
    assert res["prestage_order"]["sku_code"] == "CAP-50UF-RUN"
    assert res["prestage_order"]["status"] == "STAGED"

    out_resp = client.post(
        f"/api/video-triage/sessions/{session['id']}/outcome",
        headers=customer_headers,
        json={"first_visit_fixed": True, "visit_avoided": False, "customer_rating": 5},
    )
    assert out_resp.status_code == 201
    assert out_resp.get_json()["data"]["customer_rating"] == 5


def test_video_triage_diy_resolution_avoids_visit(client, customer_headers, admin_headers):
    sess_resp = client.post(
        "/api/video-triage/sessions",
        headers=customer_headers,
        json={
            "appliance_type": "WASHING_MACHINE",
            "symptom_summary": "Drain filter blocked showing OE alarm on front load",
        },
    )
    assert sess_resp.status_code == 201
    sid = sess_resp.get_json()["data"]["id"]

    diy_resp = client.post(
        f"/api/video-triage/sessions/{sid}/assess",
        headers=admin_headers,
        json={
            "probable_fault_code": "OE-FILTER",
            "verdict": "DIY_SAFE_RESOLVED",
            "notes": "Guided customer to clear coin trap after unplugging mains",
        },
    )
    assert diy_resp.status_code == 201
    diy_data = diy_resp.get_json()["data"]
    assert diy_data["session"]["status"] == "RESOLVED_REMOTE"
    assert diy_data["finding"]["inspection_cap_inr"] == 0.0
    assert diy_data["prestage_order"] is None

    ov_resp = client.get("/api/video-triage/overview", headers=customer_headers)
    assert ov_resp.status_code == 200
    assert ov_resp.get_json()["data"]["kpis"]["diy_avoided_visits"] >= 1


def test_video_triage_validation_errors(client, customer_headers, technician_headers):
    bad_app = client.post(
        "/api/video-triage/sessions",
        headers=customer_headers,
        json={"appliance_type": "TOASTER", "symptom_summary": "No power on switch"},
    )
    assert bad_app.status_code == 400

    missing_sess = client.post(
        "/api/video-triage/sessions/999999/assess",
        headers=technician_headers,
        json={"probable_fault_code": "E1", "verdict": "DIY_SAFE_RESOLVED"},
    )
    assert missing_sess.status_code == 404
