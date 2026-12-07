"""
API integration tests for Domain 42 (/api/partner-onboarding).
"""


def test_partner_onboarding_full_kyc_bgv_and_kit_progression(client, admin_headers, technician_headers):
    r_app = client.post(
        '/api/partner-onboarding/applications',
        headers=technician_headers,
        json={'applicant_name': 'Suresh Nair', 'phone': '9845011223', 'city_code': 'BLR', 'primary_trade': 'HVAC', 'experience_years': 5},
    )
    assert r_app.status_code == 201
    app_id = r_app.get_json()['data']['id']

    # Kit cannot dispatch before BGV passes
    r_early_kit = client.post(f'/api/partner-onboarding/applications/{app_id}/kit', headers=admin_headers, json={'uniform_size': 'L'})
    assert r_early_kit.status_code == 422

    # Verify Aadhaar + PAN -> DOCS_VERIFIED
    client.post(f'/api/partner-onboarding/applications/{app_id}/kyc', headers=admin_headers, json={'doc_type': 'AADHAAR', 'masked_number': 'XXXX-XXXX-1001'})
    r_pan = client.post(f'/api/partner-onboarding/applications/{app_id}/kyc', headers=admin_headers, json={'doc_type': 'PAN', 'masked_number': 'ABCDE1234F'})
    assert r_pan.get_json()['data']['application']['stage'] == 'DOCS_VERIFIED'

    # Pass BGV -> BGV_PASSED
    r_bgv = client.post(
        f'/api/partner-onboarding/applications/{app_id}/bgv',
        headers=admin_headers,
        json={'agency_name': 'AuthBridge', 'police_clearance_ok': True, 'address_verified_ok': True},
    )
    assert r_bgv.status_code == 201
    assert r_bgv.get_json()['data']['application']['stage'] == 'BGV_PASSED'

    # Dispatch starter kit -> ACTIVE_PARTNER
    r_kit = client.post(f'/api/partner-onboarding/applications/{app_id}/kit', headers=admin_headers, json={'uniform_size': 'XL'})
    assert r_kit.status_code == 201
    assert r_kit.get_json()['data']['application']['stage'] == 'ACTIVE_PARTNER'
    assert r_kit.get_json()['data']['application']['readiness_score'] == 90.0
