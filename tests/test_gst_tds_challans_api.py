"""
Tests for GST & TDS Challans REST API (/api/tds-challans).
"""


def test_gst_tds_challan_deposit_and_form16a(client, admin_headers, technician_headers):
    batch_resp = client.post(
        "/api/tds-challans/batches",
        headers=admin_headers,
        json={
            "fiscal_period": "2026-12",
            "section_code": "194C",
            "technician_id": 4,
            "gross_payout_inr": 50000.0,
            "tds_rate_pct": 1.0,
        },
    )
    assert batch_resp.status_code == 201
    batch = batch_resp.get_json()["data"]["batch"]
    assert batch["total_deducted_inr"] == 500.0
    assert batch["status"] == "DRAFT"

    dep_resp = client.post(
        f"/api/tds-challans/batches/{batch['id']}/deposit",
        headers=admin_headers,
        json={"bsr_code": "0510023", "challan_cin": "CIN26120999", "quarter_label": "Q3"},
    )
    assert dep_resp.status_code == 201
    dep_data = dep_resp.get_json()["data"]
    assert dep_data["batch"]["status"] == "DEPOSITED"
    assert len(dep_data["certificates"]) == 1
    assert dep_data["certificates"][0]["is_downloadable"] is True

    ov_resp = client.get("/api/tds-challans/overview", headers=technician_headers)
    assert ov_resp.status_code == 200
    assert len(ov_resp.get_json()["data"]["certificates"]) >= 1
