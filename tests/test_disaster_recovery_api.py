"""
API integration tests for Domain 35 (/api/disaster-recovery).
"""


def test_sre_slo_circuit_breaker_backup_and_runbook_flow(client, admin_headers, customer_headers):
    assert client.get('/api/disaster-recovery/overview', headers=customer_headers).status_code == 403

    r_slo = client.post(
        '/api/disaster-recovery/slos',
        headers=admin_headers,
        json={'service_name': 'booking-dispatch-api', 'target_availability_pct': 99.9, 'rolling_window_days': 30},
    )
    assert r_slo.status_code == 201
    slo_id = r_slo.get_json()['data']['id']

    r_tel = client.post(
        f'/api/disaster-recovery/slos/{slo_id}/telemetry',
        headers=admin_headers,
        json={'total_delta': 1000, 'failed_delta': 2},
    )
    assert r_tel.status_code == 200
    assert r_tel.get_json()['data']['status'] == 'BUDGET_EXHAUSTED'

    # Circuit breaker trip & reset
    assert client.post(
        '/api/disaster-recovery/circuit-breakers',
        headers=admin_headers,
        json={'subsystem_key': 'erp-webhook', 'failure_threshold': 2, 'cooldown_seconds': 30},
    ).status_code == 201

    client.post('/api/disaster-recovery/circuit-breakers/erp-webhook/event', headers=admin_headers, json={'outcome': 'FAILURE'})
    r_trip = client.post('/api/disaster-recovery/circuit-breakers/erp-webhook/event', headers=admin_headers, json={'outcome': 'FAILURE'})
    assert r_trip.status_code == 200
    assert r_trip.get_json()['data']['state'] == 'OPEN'

    # Backup verification run + runbook execution
    r_bkp = client.post(
        '/api/disaster-recovery/backups/verify',
        headers=admin_headers,
        json={
            'storage_target': 's3://fixconnect-dr-vault/2026-12-07.sql.gz',
            'sha256_checksum': 'a' * 64,
            'size_mb': 412.5,
            'restore_duration_sec': 185.0,
        },
    )
    assert r_bkp.status_code == 201
    assert r_bkp.get_json()['data']['verification_status'] == 'VERIFIED'

    r_rb = client.post(
        '/api/disaster-recovery/runbooks',
        headers=admin_headers,
        json={'title': 'ERP Webhook Fallback', 'severity': 'SEV2', 'subsystem_key': 'erp-webhook', 'steps': ['Enable DLQ', 'Drain retry queue']},
    )
    assert r_rb.status_code == 201
    rb_id = r_rb.get_json()['data']['id']
    assert client.post(f'/api/disaster-recovery/runbooks/{rb_id}/execute', headers=admin_headers).get_json()['data']['execution_count'] == 1
