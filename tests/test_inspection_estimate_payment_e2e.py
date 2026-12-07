"""
End-to-end tests for Customer Inspection, Estimate Decision (Approve & Repair Later),
Internal Payment, Customer Complaints Listing, and Notifications Read Flow.
"""

from datetime import date, timedelta


def _create_test_booking(client, customer_headers, device_category="Washing Machine"):
    tomorrow = (date.today() + timedelta(days=2)).isoformat()
    res = client.post(
        "/api/bookings",
        headers=customer_headers,
        json={
            "technician_id": 1,
            "device_category": device_category,
            "problem_description": "Water inlet valve issue requiring inspection",
            "booking_date": tomorrow,
            "time_slot": "MORNING",
            "customer_address": "12 Benz Circle",
            "customer_area": "Benz Circle",
            "customer_pincode": "520010",
        },
    )
    assert res.status_code == 201
    return res.get_json()["data"]["id"]


def test_inspection_estimate_defer_payment_and_complaints_e2e(client, customer_headers, technician_headers):
    booking_id = _create_test_booking(client, customer_headers)

    # Technician accepts, arrives, and submits doorstep inspection
    assert client.post(f"/api/technician/requests/{booking_id}/accept", headers=technician_headers).status_code == 200
    assert client.put(f"/api/bookings/{booking_id}/status", headers=technician_headers, json={"status": "ON_THE_WAY"}).status_code == 200
    assert client.put(f"/api/bookings/{booking_id}/status", headers=technician_headers, json={"status": "ARRIVED"}).status_code == 200

    r_insp = client.post(
        "/api/inspections",
        headers=technician_headers,
        json={
            "booking_id": booking_id,
            "diagnosed_problem": "Solenoid coil open circuit",
            "root_cause": "Voltage spike damaged coil",
            "recommended_action": "Replace dual inlet solenoid valve",
            "required_parts": "Solenoid Valve",
            "technician_notes": "Drum motor verified healthy",
        },
    )
    assert r_insp.status_code == 201

    r_insp_get = client.get(f"/api/inspections/{booking_id}", headers=customer_headers)
    assert r_insp_get.status_code == 200
    assert r_insp_get.get_json()["data"]["diagnosed_problem"] == "Solenoid coil open circuit"

    # Technician submits transparent quote -> customer chooses REPAIR_LATER -> pays only INR 199
    r_est = client.post(
        "/api/estimates",
        headers=technician_headers,
        json={
            "booking_id": booking_id,
            "items": [
                {"item_name": "Solenoid Valve", "item_type": "PART", "quantity": 1, "unit_price": 1200.0},
                {"item_name": "Installation Labor", "item_type": "LABOR", "quantity": 1, "unit_price": 500.0},
            ],
        },
    )
    assert r_est.status_code == 201

    r_est_get = client.get(f"/api/estimates/{booking_id}", headers=customer_headers)
    assert r_est_get.status_code == 200

    r_dec = client.post(
        f"/api/estimates/{booking_id}/decision",
        headers=customer_headers,
        json={"decision": "REPAIR_LATER", "notes": "Will schedule next month"},
    )
    assert r_dec.status_code == 200

    r_pay = client.post(
        "/api/payments",
        headers=customer_headers,
        json={"booking_id": booking_id, "payment_method": "UPI_SIMULATION"},
    )
    assert r_pay.status_code == 201
    pay_data = r_pay.get_json()["data"]
    assert pay_data["payment_type"] == "INSPECTION_ONLY"
    assert float(pay_data["amount"]) == 199.0

    # Customer files complaint and reads GET /api/customer/complaints + marks notifications read
    r_comp = client.post(
        "/api/complaints",
        headers=customer_headers,
        json={
            "booking_id": booking_id,
            "category": "WRONG_ESTIMATE",
            "description": "Need clarification on quoted spare part pricing",
        },
    )
    assert r_comp.status_code == 201

    r_comp_list = client.get("/api/customer/complaints", headers=customer_headers)
    assert r_comp_list.status_code == 200
    assert any(c["booking_id"] == booking_id for c in r_comp_list.get_json()["data"])

    r_notif = client.get("/api/notifications", headers=customer_headers)
    assert r_notif.status_code == 200
    r_read_all = client.put("/api/notifications/read-all", headers=customer_headers)
    assert r_read_all.status_code == 200
