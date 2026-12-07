"""
API integration tests for Appliance Recall Notices (Domain 65).
"""


def test_recall_bulletin_serial_match_zero_fee_remedy_and_oem_claim(client, admin_headers, customer_headers):
    r_bul = client.post(
        '/api/recall-notices/bulletins',
        headers=admin_headers,
        json={
            'bulletin_code': 'REC-WHR-65',
            'manufacturer': 'Whirlpool',
            'device_category': 'WASHING_MACHINE',
            'model_pattern': 'FL-7KG-*',
            'serial_prefix': 'WHR25',
            'defect_hazard': 'Door latch thermal overload risk',
        },
    )
    assert r_bul.status_code == 201
    bid = r_bul.get_json()['data']['id']

    r_match = client.post('/api/recall-notices/match', headers=customer_headers, json={'customer_id': 1, 'serial_number': 'WHR25-88210'})
    assert r_match.status_code == 201 and r_match.get_json()['data']['recalled'] is True
    asset_id = r_match.get_json()['data']['asset']['id']

    r_rem = client.post(
        f'/api/recall-notices/assets/{asset_id}/remedy',
        headers=customer_headers,
        json={'remedy_notes': 'Replaced latch harness with OEM kit'},
    )
    assert r_rem.status_code == 201
    disp = r_rem.get_json()['data']['dispatch']
    assert disp['booking_fee_inr'] == 0.0 and disp['inspection_fee_inr'] == 0.0

    r_clm = client.post(f'/api/recall-notices/bulletins/{bid}/claim', headers=admin_headers, json={'claim_per_unit_inr': 950.0})
    assert r_clm.status_code == 201 and r_clm.get_json()['data']['claim_amount_inr'] == 950.0
