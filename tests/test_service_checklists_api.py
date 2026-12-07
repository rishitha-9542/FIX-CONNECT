"""
API integration tests for Domain 43 (/api/service-checklists).
"""


def test_service_checklist_sop_execution_and_customer_pin_signoff(client, admin_headers, technician_headers, customer_headers):
    r_tpl = client.post(
        '/api/service-checklists/templates',
        headers=admin_headers,
        json={
            'template_code': 'SOP-AC-43',
            'device_category': 'AIR_CONDITIONER',
            'service_type': 'REPAIR',
            'title': 'Split AC Refrigerant & Safety SOP',
            'estimated_minutes': 60,
            'steps': [
                {'step_order': 1, 'step_title': 'Earth Leakage Test', 'is_critical_safety': True, 'expected_reading_unit': 'mA'},
                {'step_order': 2, 'step_title': 'Suction Pressure Check', 'is_critical_safety': False, 'expected_reading_unit': 'PSI'},
            ],
        },
    )
    assert r_tpl.status_code == 201
    tpl_data = r_tpl.get_json()['data']
    tpl_id = tpl_data['template']['id']
    step_ids = [s['id'] for s in tpl_data['steps']]

    r_exe = client.post(
        '/api/service-checklists/executions',
        headers=technician_headers,
        json={'booking_id': 501, 'technician_id': 4, 'template_id': tpl_id, 'customer_signoff_pin': '9944'},
    )
    assert r_exe.status_code == 201
    exe_id = r_exe.get_json()['data']['id']

    for sid, val in zip(step_ids, ['0.2 mA', '118 PSI']):
        r_st = client.post(
            f'/api/service-checklists/executions/{exe_id}/steps',
            headers=technician_headers,
            json={'step_id': sid, 'passed': True, 'measured_value': val},
        )
        assert r_st.status_code == 201

    # Wrong PIN -> 403; correct PIN -> SIGNED_OFF
    r_bad_pin = client.post(f'/api/service-checklists/executions/{exe_id}/signoff', headers=customer_headers, json={'pin': '0000'})
    assert r_bad_pin.status_code == 403

    r_ok_pin = client.post(f'/api/service-checklists/executions/{exe_id}/signoff', headers=customer_headers, json={'pin': '9944'})
    assert r_ok_pin.status_code == 200 and r_ok_pin.get_json()['data']['status'] == 'SIGNED_OFF'
