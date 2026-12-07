"""
API integration tests for Domain 32 (/api/route-optimization).
"""


def test_dispatch_wave_vrp_insertion_and_mileage_flow(client, admin_headers, technician_headers):
    r_wave = client.post(
        '/api/route-optimization/waves',
        headers=admin_headers,
        json={'service_date': '2026-12-08', 'zone_name': 'Benz Circle Zone', 'shift_window': 'MORNING'},
    )
    assert r_wave.status_code == 201
    wave_id = r_wave.get_json()['data']['id']

    for booking_ref, lat, lon in [('BK-RO-1', 16.525, 80.662), ('BK-RO-2', 16.511, 80.651), ('BK-RO-3', 16.518, 80.656)]:
        r_stop = client.post(
            f'/api/route-optimization/waves/{wave_id}/stops',
            headers=admin_headers,
            json={
                'technician_id': 1,
                'booking_id': booking_ref,
                'customer_area': 'Benz Circle',
                'latitude': lat,
                'longitude': lon,
            },
        )
        assert r_stop.status_code == 201

    r_emg = client.post(
        f'/api/route-optimization/waves/{wave_id}/emergency-insert',
        headers=admin_headers,
        json={'booking_id': 'BK-EMG-9', 'latitude': 16.515, 'longitude': 80.654, 'urgency_tier': 'CRITICAL'},
    )
    assert r_emg.status_code == 201
    assert r_emg.get_json()['data']['recommended_technician_id'] == 1

    # Technician submits mileage claim matching planned tour
    r_claim = client.post(
        f'/api/route-optimization/waves/{wave_id}/mileage-claims',
        headers=technician_headers,
        json={'odometer_start_km': 12400.0, 'odometer_end_km': 12406.0},
    )
    assert r_claim.status_code == 201
    claim_id = r_claim.get_json()['data']['id']

    r_dec = client.post(
        f'/api/route-optimization/mileage-claims/{claim_id}/decision',
        headers=admin_headers,
        json={'decision': 'APPROVED', 'reviewer_note': 'Verified against planned stops'},
    )
    assert r_dec.status_code == 200
    assert r_dec.get_json()['data']['status'] == 'APPROVED'

    r_csv = client.get('/api/route-optimization/export.csv', headers=admin_headers)
    assert r_csv.status_code == 200
    assert 'wave_code' in r_csv.get_data(as_text=True)
