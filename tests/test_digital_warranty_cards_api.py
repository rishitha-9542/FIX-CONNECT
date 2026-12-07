"""
Tests for Digital Warranty Cards REST API (/api/warranty-cards).
"""


def test_digital_warranty_card_transfer_and_preclaim(client, technician_headers, customer_headers):
    issue_resp = client.post(
        "/api/warranty-cards/cards",
        headers=technician_headers,
        json={
            "serial_number": "SAM-AC-77881",
            "appliance_type": "SPLIT_AC",
            "owner_user_id": 1,
            "coverage_months": 24,
        },
    )
    assert issue_resp.status_code == 201
    issued = issue_resp.get_json()["data"]
    assert issued["perk"]["inspection_cap_inr"] == 199.0
    card_id = issued["card"]["id"]

    tr_resp = client.post(
        f"/api/warranty-cards/cards/{card_id}/transfer",
        headers=customer_headers,
        json={"to_user_id": 2},
    )
    assert tr_resp.status_code == 201
    assert tr_resp.get_json()["data"]["card"]["owner_user_id"] == 2

    chk_resp = client.post(
        f"/api/warranty-cards/cards/{card_id}/preclaim",
        headers=customer_headers,
        json={"booking_ref": "BK-DWC-101"},
    )
    assert chk_resp.status_code == 201
    chk_data = chk_resp.get_json()["data"]
    assert chk_data["check"]["is_eligible"] is True
    assert chk_data["remaining_claims"] == 1
