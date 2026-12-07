"""
API integration tests for Domain 46 (/api/fleet-maintenance).
"""


def test_fleet_vehicle_compliance_service_and_ev_reimbursement(client, technician_headers):
    r_v1 = client.post(
        '/api/fleet-maintenance/vehicles',
        headers=technician_headers,
        json={
            'vehicle_reg': 'KA05EV9001',
            'technician_id': 4,
            'vehicle_type': 'EV_SCOOTER',
            'odometer_km': 2500,
            'insurance_expiry': '2027-05-01',
            'puc_expiry': '2027-05-01',
            'as_of_date': '2026-12-07',
        },
    )
    assert r_v1.status_code == 201
    v_id = r_v1.get_json()['data']['id']

    r_srv = client.post(
        f'/api/fleet-maintenance/vehicles/{v_id}/service',
        headers=technician_headers,
        json={'service_type': 'PERIODIC', 'odometer_km': 3200, 'cost_inr': 850.0},
    )
    assert r_srv.status_code == 201 and r_srv.get_json()['data']['next_due_km'] == 6200

    r_chg = client.post(
        f'/api/fleet-maintenance/vehicles/{v_id}/ev-charge',
        headers=technician_headers,
        json={'kwh_consumed': 12.0},
    )
    assert r_chg.status_code == 201 and r_chg.get_json()['data']['reimbursable_inr'] == 102.0

    # Register expired vehicle -> GROUNDED with alert
    r_v2 = client.post(
        '/api/fleet-maintenance/vehicles',
        headers=technician_headers,
        json={
            'vehicle_reg': 'KA05EV0002',
            'technician_id': 5,
            'vehicle_type': 'MOTORBIKE',
            'odometer_km': 9000,
            'insurance_expiry': '2026-11-01',
            'puc_expiry': '2026-11-01',
            'as_of_date': '2026-12-07',
        },
    )
    assert r_v2.status_code == 201 and r_v2.get_json()['data']['compliance_status'] == 'GROUNDED'
