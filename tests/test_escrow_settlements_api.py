"""
API integration tests for Domain 36 (/api/escrow-settlements).
"""


def test_escrow_split_batch_holdback_and_retry_flow(client, admin_headers, customer_headers):
    assert client.get('/api/escrow-settlements/overview', headers=customer_headers).status_code == 403

    r_inst = client.post(
        '/api/escrow-settlements/instructions',
        headers=admin_headers,
        json={'booking_id': 'BK-ES-101', 'technician_id': 1, 'gross_collected_inr': 2360.0, 'parts_supplier_split_inr': 400.0},
    )
    assert r_inst.status_code == 201
    inst_id = r_inst.get_json()['data']['id']

    r_batch = client.post('/api/escrow-settlements/batches/run', headers=admin_headers, json={'settlement_cycle': 'T_PLUS_2'})
    assert r_batch.status_code == 201
    assert r_batch.get_json()['data']['instruction_count'] == 1

    # Holdback release + retry queue progression
    r_rel = client.post('/api/escrow-settlements/reserves/1/decision', headers=admin_headers, json={'action': 'RELEASE', 'note': '30-day warranty clear'})
    assert r_rel.status_code == 200
    assert r_rel.get_json()['data']['status'] == 'RELEASED'

    r_rty = client.post('/api/escrow-settlements/retries', headers=admin_headers, json={'instruction_id': inst_id, 'failure_reason': 'NPCI timeout'})
    assert r_rty.status_code == 201
    rty_id = r_rty.get_json()['data']['id']

    r_adv = client.post(f'/api/escrow-settlements/retries/{rty_id}/advance', headers=admin_headers, json={'succeeded': True})
    assert r_adv.status_code == 200
    assert r_adv.get_json()['data']['status'] == 'SUCCEEDED'
