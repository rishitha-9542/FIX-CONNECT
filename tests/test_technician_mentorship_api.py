"""
Tests for Technician Mentorship REST API (/api/mentorship).
"""


def test_technician_mentorship_graduation_flow(client, admin_headers, technician_headers):
    pair_resp = client.post(
        "/api/mentorship/pairings",
        headers=admin_headers,
        json={
            "mentor_tech_id": 4,
            "apprentice_tech_id": 12,
            "appliance_track": "AC",
            "target_sessions": 2,
        },
    )
    assert pair_resp.status_code == 201
    pairing = pair_resp.get_json()["data"]
    assert pairing["status"] == "ACTIVE"

    s1 = client.post(
        "/api/mentorship/sessions",
        headers=technician_headers,
        json={"pairing_id": pairing["id"], "booking_ref": "BK-901", "mentor_score": 8, "safety_passed": True},
    )
    assert s1.status_code == 201
    assert s1.get_json()["data"]["readiness"]["ready_for_solo"] is False

    s2 = client.post(
        "/api/mentorship/sessions",
        headers=technician_headers,
        json={"pairing_id": pairing["id"], "booking_ref": "BK-902", "mentor_score": 10, "safety_passed": True},
    )
    assert s2.status_code == 201
    data2 = s2.get_json()["data"]
    assert data2["readiness"]["ready_for_solo"] is True
    assert data2["pairing"]["status"] == "GRADUATED"
    assert data2["graduation_stipend"]["stipend_inr"] == 1500.0
