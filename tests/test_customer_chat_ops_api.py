"""
API integration tests for Domain 45 (/api/chat-ops).
"""


def test_chat_ops_thread_pii_masking_escalation_and_resolution(client, admin_headers, customer_headers):
    r_qr = client.post(
        '/api/chat-ops/canned-replies',
        headers=admin_headers,
        json={'reply_code': 'ETA-DELAY', 'category': 'DISPATCH', 'title': 'Traffic Delay ETA', 'body_template': 'Technician is 15 mins away.'},
    )
    assert r_qr.status_code == 201

    r_thr = client.post(
        '/api/chat-ops/threads',
        headers=customer_headers,
        json={'booking_id': 303, 'customer_id': 1, 'priority': 'HIGH'},
    )
    assert r_thr.status_code == 201
    thr_id = r_thr.get_json()['data']['id']

    r_msg = client.post(
        f'/api/chat-ops/threads/{thr_id}/messages',
        headers=customer_headers,
        json={'sender_role': 'CUSTOMER', 'sender_id': 1, 'body_text': 'Please call 9876543210 when outside'},
    )
    assert r_msg.status_code == 201
    assert r_msg.get_json()['data']['redacted_pii'] is True
    assert '[REDACTED_PHONE]' in r_msg.get_json()['data']['body_text']

    r_esc = client.post(
        f'/api/chat-ops/threads/{thr_id}/escalate',
        headers=customer_headers,
        json={'trigger_reason': 'Waiting over 25 mins'},
    )
    assert r_esc.status_code == 201
    assert r_esc.get_json()['data']['thread']['status'] == 'ESCALATED'

    r_res = client.post(f'/api/chat-ops/threads/{thr_id}/status', headers=admin_headers, json={'status': 'RESOLVED'})
    assert r_res.status_code == 200 and r_res.get_json()['data']['status'] == 'RESOLVED'
