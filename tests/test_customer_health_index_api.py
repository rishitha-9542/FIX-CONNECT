"""
Tests for Customer Health Index REST API (/api/customer-health).
"""


def test_customer_health_churn_offer_and_outcome(client, admin_headers, customer_headers):
    eval_resp = client.post(
        "/api/customer-health/evaluate",
        headers=admin_headers,
        json={"customer_id": 1, "cancellations_90d": 3, "nps_rating": 4, "delayed_visits": 1},
    )
    assert eval_resp.status_code == 201
    res = eval_resp.get_json()["data"]
    assert res["snapshot"]["risk_tier"] == "HIGH_RISK"
    assert res["offer"] is not None
    assert res["offer"]["waived_inspection_fee"] is True

    out_resp = client.post(
        f"/api/customer-health/offers/{res['offer']['id']}/outcome",
        headers=customer_headers,
        json={"retained": True, "follow_up_booking_ref": "BK-RET-551"},
    )
    assert out_resp.status_code == 201
    assert out_resp.get_json()["data"]["offer"]["status"] == "REDEEMED"
