"""
Unit & API integration tests for Escalation Desk (Domain 49).
"""

import pytest
from backend.domains.escalation_desk.validators import EscalationDeskError, validate_ticket_payload


def test_ticket_validator_rejects_bad_severity():
    with pytest.raises(EscalationDeskError):
        validate_ticket_payload({'booking_id': 1, 'customer_id': 1, 'severity': 'P9', 'summary': 'Valid summary text'})


def test_escalation_notice_goodwill_cap_and_rca_resolution(client, admin_headers, customer_headers):
    r_t = client.post(
        '/api/escalation-desk/tickets',
        headers=customer_headers,
        json={'booking_id': 602, 'customer_id': 1, 'channel': 'APP', 'severity': 'P3', 'summary': 'Repeated compressor vibration issue'},
    )
    assert r_t.status_code == 201
    tid = r_t.get_json()['data']['id']

    # P3 goodwill cap is 500 -> 800 fails 422
    r_gw_fail = client.post(f'/api/escalation-desk/tickets/{tid}/goodwill', headers=admin_headers, json={'amount_inr': 800.0})
    assert r_gw_fail.status_code == 422

    # Linking regulatory notice upgrades ticket to P1, allowing INR 1200 goodwill
    r_not = client.post(
        f'/api/escalation-desk/tickets/{tid}/notices',
        headers=admin_headers,
        json={'authority_name': 'NCH Grievance Portal', 'response_due_date': '2026-12-18'},
    )
    assert r_not.status_code == 201

    r_gw_ok = client.post(f'/api/escalation-desk/tickets/{tid}/goodwill', headers=admin_headers, json={'amount_inr': 1200.0})
    assert r_gw_ok.status_code == 201

    r_cls = client.post(
        f'/api/escalation-desk/tickets/{tid}/resolve',
        headers=admin_headers,
        json={'category': 'REPEAT_FAULT', 'corrective_action': 'Dispatched senior L3 technician and replaced mount'},
    )
    assert r_cls.status_code == 200 and r_cls.get_json()['data']['ticket']['status'] == 'RESOLVED'
