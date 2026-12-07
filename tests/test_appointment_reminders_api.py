"""
Unit & API integration tests for Appointment Reminders (Domain 57).
"""

from backend.domains.appointment_reminders.validators import is_in_quiet_hours, select_effective_channel


def test_quiet_hours_and_channel_fallback():
    assert is_in_quiet_hours(23, 21, 8) is True
    assert is_in_quiet_hours(14, 21, 8) is False
    assert select_effective_channel('WHATSAPP', False, True) == 'SMS'
    assert select_effective_channel('WHATSAPP', False, False) == 'IN_APP'


def test_appointment_reminders_quiet_deferral_fallback_and_confirm(client, admin_headers, customer_headers):
    r_rule = client.post(
        '/api/appointment-reminders/rules',
        headers=admin_headers,
        json={'rule_code': 'REM-T2H', 'offset_minutes': 120, 'channel': 'WHATSAPP', 'template_body': 'Technician arrives in 2 hours', 'respect_quiet_hours': True},
    )
    assert r_rule.status_code == 201
    rid = r_rule.get_json()['data']['id']

    client.post(
        '/api/appointment-reminders/preferences',
        headers=customer_headers,
        json={'customer_id': 1, 'whatsapp_opt_in': False, 'sms_opt_in': True},
    )

    # 22:00 IST falls in quiet hours -> DEFERRED_QUIET_HOURS via SMS fallback
    r_q = client.post(
        '/api/appointment-reminders/dispatch',
        headers=customer_headers,
        json={'booking_id': 410, 'customer_id': 1, 'rule_id': rid, 'current_hour_ist': 22},
    )
    assert r_q.status_code == 201
    assert r_q.get_json()['data']['channel_used'] == 'SMS'
    assert r_q.get_json()['data']['status'] == 'DEFERRED_QUIET_HOURS'

    # 11:00 IST dispatches immediately -> confirm slot
    r_d = client.post(
        '/api/appointment-reminders/dispatch',
        headers=customer_headers,
        json={'booking_id': 410, 'customer_id': 1, 'rule_id': rid, 'current_hour_ist': 11},
    )
    assert r_d.status_code == 201 and r_d.get_json()['data']['status'] == 'DISPATCHED'
    jid = r_d.get_json()['data']['id']

    r_cf = client.post(f'/api/appointment-reminders/jobs/{jid}/confirm', headers=customer_headers, json={'action': 'CONFIRMED'})
    assert r_cf.status_code == 200 and r_cf.get_json()['data']['job']['status'] == 'CONFIRMED'
