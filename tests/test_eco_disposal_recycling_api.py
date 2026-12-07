"""
Tests for Eco Disposal & Recycling REST API (/api/eco-recycling).
"""


def test_eco_pickup_manifest_and_green_credit(client, customer_headers, admin_headers):
    pickup_resp = client.post(
        "/api/eco-recycling/pickups",
        headers=customer_headers,
        json={"appliance_category": "OLD_FRIDGE", "estimated_weight_kg": 40.0},
    )
    assert pickup_resp.status_code == 201
    pickup_id = pickup_resp.get_json()["data"]["id"]

    man_resp = client.post(
        f"/api/eco-recycling/pickups/{pickup_id}/manifest",
        headers=admin_headers,
        json={"recycler_code": "CPCB-KAR-88", "actual_weight_kg": 42.0},
    )
    assert man_resp.status_code == 201
    res = man_resp.get_json()["data"]
    assert res["pickup"]["pickup_status"] == "RECYCLED"
    assert res["green_credit"]["credits_inr"] == 630.0
    assert res["certificate"]["verified"] is True
