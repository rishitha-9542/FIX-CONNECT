"""
Tests for Promo Budget Controls REST API (/api/promo-budgets).
"""


def test_promo_budget_circuit_breaker_locks_coupon(client, admin_headers, customer_headers):
    cap_resp = client.post(
        "/api/promo-budgets/campaigns",
        headers=admin_headers,
        json={
            "campaign_code": "COOL150",
            "city_code": "MUM",
            "budget_limit_inr": 300.0,
            "min_roas_target": 1.5,
        },
    )
    assert cap_resp.status_code == 201
    cid = cap_resp.get_json()["data"]["campaign"]["id"]

    red1 = client.post(
        f"/api/promo-budgets/campaigns/{cid}/redeem",
        headers=customer_headers,
        json={"booking_ref": "BK-PBC-1", "discount_inr": 150.0, "revenue_attributed_inr": 600.0},
    )
    assert red1.status_code == 201
    assert red1.get_json()["data"]["campaign"]["status"] == "ACTIVE"

    red2 = client.post(
        f"/api/promo-budgets/campaigns/{cid}/redeem",
        headers=customer_headers,
        json={"booking_ref": "BK-PBC-2", "discount_inr": 150.0, "revenue_attributed_inr": 500.0},
    )
    assert red2.status_code == 201
    res2 = red2.get_json()["data"]
    assert res2["campaign"]["status"] == "PAUSED_CAP"
    assert res2["coupon_lock"]["is_locked"] is True

    red3 = client.post(
        f"/api/promo-budgets/campaigns/{cid}/redeem",
        headers=customer_headers,
        json={"booking_ref": "BK-PBC-3", "discount_inr": 100.0, "revenue_attributed_inr": 400.0},
    )
    assert red3.status_code == 409
