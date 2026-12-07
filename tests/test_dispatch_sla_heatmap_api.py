"""
Tests for Dispatch SLA Heatmap REST API (/api/sla-heatmap).
"""


def test_dispatch_sla_heatmap_alert_and_reallocation(client, technician_headers, admin_headers):
    s_resp = client.post(
        "/api/sla-heatmap/samples",
        headers=technician_headers,
        json={
            "pincode": "560034",
            "hour_slot": "18:00-19:00",
            "booking_ref": "BK-DSH-101",
            "dispatch_mins": 32.0,
            "sla_target_mins": 20.0,
        },
    )
    assert s_resp.status_code == 201
    res = s_resp.get_json()["data"]
    assert res["bucket"]["breach_level"] == "RED"
    assert res["alert"] is not None

    real_resp = client.post(
        "/api/sla-heatmap/reallocations",
        headers=admin_headers,
        json={"alert_id": res["alert"]["id"], "from_pincode": "560001", "tech_count": 2},
    )
    assert real_resp.status_code == 201
    assert real_resp.get_json()["data"]["to_pincode"] == "560034"
    assert real_resp.get_json()["data"]["status"] == "DISPATCHED"
