"""
API integration tests for Alert Routing & On-Call Paging (Domain 55).
"""


def test_alert_routing_policy_shift_incident_paging_and_ack(client, admin_headers, technician_headers):
    r_pol = client.post(
        '/api/alert-routing/policies',
        headers=admin_headers,
        json={'policy_code': 'ALR-PAY-S1', 'service_domain': 'PAYMENTS', 'severity': 'SEV1', 'primary_channel': 'PAGERDUTY', 'ack_timeout_mins': 5},
    )
    assert r_pol.status_code == 201
    pol_id = r_pol.get_json()['data']['id']

    r_shf = client.post(
        '/api/alert-routing/shifts',
        headers=admin_headers,
        json={'service_domain': 'PAYMENTS', 'engineer_name': 'Kiran Rao', 'engineer_contact': '+919900112233', 'shift_date': '2026-12-07'},
    )
    assert r_shf.status_code == 201

    r_inc = client.post(
        '/api/alert-routing/incidents',
        headers=technician_headers,
        json={'policy_id': pol_id, 'summary': 'Razorpay webhook signature verification spike'},
    )
    assert r_inc.status_code == 201
    data = r_inc.get_json()['data']
    assert data['incident']['assigned_engineer'] == 'Kiran Rao'
    assert data['page']['channel'] == 'PAGERDUTY'

    inc_id = data['incident']['id']
    r_ack = client.post(f'/api/alert-routing/incidents/{inc_id}/transition', headers=technician_headers, json={'status': 'ACKNOWLEDGED'})
    assert r_ack.status_code == 200 and r_ack.get_json()['data']['status'] == 'ACKNOWLEDGED'
