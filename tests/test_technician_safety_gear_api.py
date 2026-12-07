"""
API integration tests for Technician Safety Gear (Domain 62).
"""


def test_ppe_kit_failed_audit_lockout_and_calibration_unlock(client, admin_headers, technician_headers):
    r_kit = client.post(
        '/api/safety-gear/kits',
        headers=admin_headers,
        json={'technician_id': 4, 'insulated_gloves_grade': 'CLASS_0_1000V', 'voltage_tester_serial': 'FLUKE-117-62', 'calibration_expiry': '2027-06-01'},
    )
    assert r_kit.status_code == 201
    kid = r_kit.get_json()['data']['id']

    # Failed inspection triggers automatic dispatch lockout
    r_fail = client.post(
        f'/api/safety-gear/kits/{kid}/inspect',
        headers=technician_headers,
        json={'gloves_intact': False, 'boots_compliant': True, 'tester_reading_ok': True},
    )
    assert r_fail.status_code == 201
    assert r_fail.get_json()['data']['kit']['status'] == 'LOCKED_OUT'
    assert r_fail.get_json()['data']['lockout']['is_active'] is True

    # Recalibration restores kit to COMPLIANT and clears lockout
    r_cal = client.post(
        f'/api/safety-gear/kits/{kid}/calibrate',
        headers=admin_headers,
        json={'lab_name': 'NABL Bengaluru Lab', 'new_expiry_date': '2028-06-01'},
    )
    assert r_cal.status_code == 201
    assert r_cal.get_json()['data']['kit']['status'] == 'COMPLIANT'
