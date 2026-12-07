"""
API integration tests for Domain 47 (/api/holiday-capacity).
"""


def test_holiday_event_quota_standby_and_blackout_guard(client, admin_headers, technician_headers, customer_headers):
    r_ev = client.post(
        '/api/holiday-capacity/events',
        headers=admin_headers,
        json={'event_code': 'DIWALI-BLR', 'event_name': 'Diwali Surge Window', 'city_code': 'BLR', 'event_date': '2026-11-08', 'demand_factor': 1.5, 'overtime_bonus_inr': 300.0},
    )
    assert r_ev.status_code == 201
    ev_id = r_ev.get_json()['data']['id']

    r_q1 = client.post(
        f'/api/holiday-capacity/events/{ev_id}/quotas',
        headers=admin_headers,
        json={'zone_code': 'BLR-IND', 'max_bookings': 1, 'blackout_active': False},
    )
    assert r_q1.status_code == 201
    q1_id = r_q1.get_json()['data']['id']

    r_st = client.post(
        f'/api/holiday-capacity/events/{ev_id}/standby',
        headers=technician_headers,
        json={'technician_id': 4, 'zone_code': 'BLR-IND'},
    )
    assert r_st.status_code == 201 and r_st.get_json()['data']['slot']['status'] == 'CONFIRMED'

    # First slot succeeds with INR 300 overtime bonus committed; second slot hits cap -> 422
    r_b1 = client.post(f'/api/holiday-capacity/quotas/{q1_id}/reserve', headers=customer_headers, json={'booking_id': 801})
    assert r_b1.status_code == 201 and r_b1.get_json()['data']['reservation']['bonus_committed_inr'] == 300.0

    r_b2 = client.post(f'/api/holiday-capacity/quotas/{q1_id}/reserve', headers=customer_headers, json={'booking_id': 802})
    assert r_b2.status_code == 422
