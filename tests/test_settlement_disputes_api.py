"""
Unit & API integration tests for Settlement Disputes (Domain 58).
"""


def test_settlement_dispute_evidence_and_adjudication_flow(client, admin_headers, technician_headers):
    r_t = client.post(
        '/api/settlement-disputes/tickets',
        headers=technician_headers,
        json={'technician_id': 4, 'booking_id': 880, 'dispute_category': 'PARTS_REIMBURSEMENT', 'claimed_amount_inr': 650.0},
    )
    assert r_t.status_code == 201
    tid = r_t.get_json()['data']['id']

    r_ev = client.post(
        f'/api/settlement-disputes/tickets/{tid}/evidence',
        headers=technician_headers,
        json={'evidence_type': 'VENDOR_BILL', 'notes': 'Purchased capacitor on urgent evening call'},
    )
    assert r_ev.status_code == 201

    r_adj = client.post(
        f'/api/settlement-disputes/tickets/{tid}/adjudicate',
        headers=admin_headers,
        json={'approve': True, 'approved_amount_inr': 650.0, 'decision_note': 'Verified vendor receipt'},
    )
    assert r_adj.status_code == 200
    data = r_adj.get_json()['data']
    assert data['ticket']['status'] == 'APPROVED_CREDIT'
    assert data['adjustment']['amount_inr'] == 650.0
