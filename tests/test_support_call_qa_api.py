"""
API integration tests for Support Call QA (Domain 67).
"""


def test_support_qa_rubric_failing_audit_coaching_and_calibration(client, admin_headers):
    r_rub = client.post(
        '/api/support-qa/rubrics',
        headers=admin_headers,
        json={'rubric_code': 'QA-VOICE-67', 'title': 'Inbound Booking Empathy Rubric', 'passing_score': 80.0},
    )
    assert r_rub.status_code == 201
    rid = r_rub.get_json()['data']['id']

    # Failing score triggers coaching action automatically
    r_aud = client.post(
        '/api/support-qa/audits',
        headers=admin_headers,
        json={'rubric_id': rid, 'agent_id': 12, 'ticket_ref': 'TKT-6701', 'empathy_score': 70.0, 'policy_score': 65.0, 'resolution_score': 70.0},
    )
    assert r_aud.status_code == 201
    data = r_aud.get_json()['data']
    assert data['audit']['passed'] is False
    assert data['coaching_action']['agent_id'] == 12

    r_cal = client.post('/api/support-qa/calibration', headers=admin_headers, json={'reviewer_a_score': 84.0, 'reviewer_b_score': 86.0})
    assert r_cal.status_code == 201 and r_cal.get_json()['data']['calibrated'] is True
