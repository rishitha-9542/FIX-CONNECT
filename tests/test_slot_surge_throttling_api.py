"""
Tests for Slot Surge Throttling REST API (/api/slot-throttling).
"""


def test_slot_surge_throttling_waitlist_and_voucher(client, admin_headers, customer_headers):
    gate_resp = client.post(
        "/api/slot-throttling/gates",
        headers=admin_headers,
        json={
            "hub_code": "BLR-SOUTH",
            "slot_window": "10:00-12:00",
            "max_bookings": 2,
            "booked_count": 1,
        },
    )
    assert gate_resp.status_code == 201
    gate_id = gate_resp.get_json()["data"]["id"]

    admit1 = client.post(
        "/api/slot-throttling/admit",
        headers=customer_headers,
        json={"gate_id": gate_id, "booking_ref": "BK-SLOT-1"},
    )
    assert admit1.status_code == 201
    assert admit1.get_json()["data"]["admitted"] is True

    admit2 = client.post(
        "/api/slot-throttling/admit",
        headers=customer_headers,
        json={"gate_id": gate_id, "booking_ref": "BK-SLOT-2"},
    )
    assert admit2.status_code == 201
    spill = admit2.get_json()["data"]
    assert spill["admitted"] is False
    assert spill["gate"]["throttle_mode"] == "SHED_LOAD"
    assert spill["voucher"]["booking_fee_inr"] == 0.0
    assert spill["voucher"]["discount_inr"] == 100.0
