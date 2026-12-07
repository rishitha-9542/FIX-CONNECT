"""
Tests for Spare Demand Spikes REST API (/api/demand-spikes).
"""


def test_spare_demand_spikes_lifecycle(client, admin_headers, customer_headers):
    sig_resp = client.post(
        "/api/demand-spikes/signals",
        headers=admin_headers,
        json={"city_code": "DEL", "condition_type": "HEATWAVE", "severity_multiplier": 1.8},
    )
    assert sig_resp.status_code == 201
    signal = sig_resp.get_json()["data"]
    assert signal["city_code"] == "DEL"
    assert signal["is_active"] is True

    ovr_resp = client.post(
        "/api/demand-spikes/overrides",
        headers=admin_headers,
        json={
            "signal_id": signal["id"],
            "sku_code": "COMP-15T-R32",
            "base_buffer_qty": 10,
            "current_stock_qty": 5,
            "unit_cost_inr": 1200.0,
        },
    )
    assert ovr_resp.status_code == 201
    ovr_data = ovr_resp.get_json()["data"]
    assert ovr_data["override"]["boosted_buffer_qty"] == 18
    assert ovr_data["emergency_po"] is not None
    assert ovr_data["emergency_po"]["qty_ordered"] == 13

    overview = client.get("/api/demand-spikes/overview", headers=customer_headers)
    assert overview.status_code == 200
    body = overview.get_json()["data"]
    assert len(body["signals"]) >= 1
    assert len(body["emergency_pos"]) >= 1
