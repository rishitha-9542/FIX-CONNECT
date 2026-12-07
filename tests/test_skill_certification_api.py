"""
API integration tests for Domain 37 (/api/skill-certification).
"""


def test_skill_certification_mentor_license_and_eligibility_gate(client, admin_headers, technician_headers):
    r_trk = client.post(
        '/api/skill-certification/tracks',
        headers=admin_headers,
        json={'device_category': 'AIR_CONDITIONER', 'safety_tier': 'REFRIGERANT_PRESSURE', 'validity_months': 12, 'min_practical_score': 80, 'requires_mentor_signoff': True},
    )
    assert r_trk.status_code == 201
    track_id = r_trk.get_json()['data']['id']

    # Attempting to issue license before mentor signoff fails 422
    r_early = client.post(
        '/api/skill-certification/licenses',
        headers=admin_headers,
        json={'technician_id': 1, 'track_id': track_id, 'practical_score': 88},
    )
    assert r_early.status_code == 422

    # Record passing mentor assessment, issue license, verify eligible, then revoke & verify ineligible
    r_assm = client.post(
        '/api/skill-certification/assessments',
        headers=technician_headers,
        json={'technician_id': 1, 'mentor_technician_id': 2, 'track_id': track_id, 'safety_score': 92, 'diagnostics_score': 86, 'customer_comms_score': 84},
    )
    assert r_assm.status_code == 201 and r_assm.get_json()['data']['passed'] is True

    r_lic = client.post(
        '/api/skill-certification/licenses',
        headers=admin_headers,
        json={'technician_id': 1, 'track_id': track_id, 'practical_score': 88},
    )
    assert r_lic.status_code == 201
    lic_id = r_lic.get_json()['data']['id']

    r_el = client.post('/api/skill-certification/eligibility/check', headers=technician_headers, json={'technician_id': 1, 'device_category': 'AIR_CONDITIONER'})
    assert r_el.status_code == 200 and r_el.get_json()['data']['eligible'] is True

    client.post(f'/api/skill-certification/licenses/{lic_id}/revoke', headers=admin_headers)
    r_el2 = client.post('/api/skill-certification/eligibility/check', headers=technician_headers, json={'technician_id': 1, 'device_category': 'AIR_CONDITIONER'})
    assert r_el2.get_json()['data']['eligible'] is False
