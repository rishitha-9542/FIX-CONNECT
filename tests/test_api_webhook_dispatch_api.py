"""
Unit & API integration tests for API Webhook Dispatch (Domain 64).
"""

from backend.domains.api_webhook_dispatch.validators import compute_backoff_seconds, sign_webhook_payload


def test_hmac_signature_and_backoff_math():
    sig = sign_webhook_payload('secret_key', '{"event":"ok"}')
    assert sig.startswith('sha256=') and len(sig) == 71
    assert compute_backoff_seconds(1) == 30
    assert compute_backoff_seconds(2) == 60
    assert compute_backoff_seconds(3) == 120


def test_webhook_dispatch_retry_dlq_and_replay(client, admin_headers, technician_headers):
    r_ep = client.post(
        '/api/webhook-dispatch/endpoints',
        headers=admin_headers,
        json={'partner_name': 'Zoho Books', 'target_url': 'https://hooks.zoho.local/fc', 'event_topic': 'PAYOUT.SETTLED', 'signing_secret': 'whsec_64'},
    )
    assert r_ep.status_code == 201
    ep_id = r_ep.get_json()['data']['id']

    # Initial dispatch fails HTTP 503 -> RETRY_SCHEDULED (30s backoff)
    r_d = client.post(
        '/api/webhook-dispatch/dispatch',
        headers=technician_headers,
        json={'endpoint_id': ep_id, 'event_topic': 'PAYOUT.SETTLED', 'payload': {'payout_id': 91}, 'simulated_http_status': 503},
    )
    assert r_d.status_code == 201
    job = r_d.get_json()['data']
    assert job['status'] == 'RETRY_SCHEDULED'
    assert job['next_retry_seconds'] == 30

    # Second 502 retry -> 60s; Third 500 -> DEAD_LETTER; Fourth replay 200 -> DELIVERED
    client.post(f"/api/webhook-dispatch/deliveries/{job['id']}/replay", headers=admin_headers, json={'simulated_http_status': 502})
    r_dlq = client.post(f"/api/webhook-dispatch/deliveries/{job['id']}/replay", headers=admin_headers, json={'simulated_http_status': 500})
    assert r_dlq.get_json()['data']['delivery']['status'] == 'DEAD_LETTER'

    r_ok = client.post(f"/api/webhook-dispatch/deliveries/{job['id']}/replay", headers=admin_headers, json={'simulated_http_status': 200})
    assert r_ok.status_code == 201 and r_ok.get_json()['data']['delivery']['status'] == 'DELIVERED'
