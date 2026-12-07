"""
API integration tests for Domain 41 (/api/fraud-telemetry).
"""


def test_fraud_telemetry_rule_evaluate_hold_and_release_flow(client, admin_headers, technician_headers):
    r_rule = client.post(
        '/api/fraud-telemetry/rules',
        headers=admin_headers,
        json={
            'rule_code': 'FRD-COD-41',
            'entity_scope': 'TECHNICIAN',
            'metric_name': 'cod_shortfall',
            'max_events_per_hour': 2,
            'risk_weight': 40.0,
            'action_on_breach': 'AUTO_HOLD',
        },
    )
    assert r_rule.status_code == 201

    r_dev = client.post(
        '/api/fraud-telemetry/devices',
        headers=technician_headers,
        json={'fingerprint_hash': 'fp_abc123456789', 'user_id': 4, 'ip_prefix': '103.20.4.0/24', 'user_agent_family': 'Chrome', 'is_blocked': True},
    )
    assert r_dev.status_code == 201

    r_eval = client.post(
        '/api/fraud-telemetry/evaluate',
        headers=technician_headers,
        json={
            'entity_type': 'TECHNICIAN',
            'entity_id': 4,
            'metric_name': 'cod_shortfall',
            'events_in_window': 5,
            'fingerprint_hash': 'fp_abc123456789',
            'payout_amount_inr': 2500.0,
        },
    )
    assert r_eval.status_code == 201
    ev = r_eval.get_json()['data']
    assert ev['scoring']['decision'] == 'AUTO_HOLD'
    assert ev['hold']['status'] == 'HELD'
    sig_id = ev['signal']['id']

    # Clearing false positive releases held payout automatically
    r_res = client.post(f'/api/fraud-telemetry/signals/{sig_id}/resolve', headers=admin_headers, json={'status': 'FALSE_POSITIVE'})
    assert r_res.status_code == 200 and r_res.get_json()['data']['status'] == 'FALSE_POSITIVE'

    r_ov = client.get('/api/fraud-telemetry/overview', headers=admin_headers)
    assert r_ov.status_code == 200
    assert r_ov.get_json()['data']['kpis']['held_amount_inr'] == 0.0
