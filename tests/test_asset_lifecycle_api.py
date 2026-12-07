"""
API integration & IDOR security tests for Domain 31 (/api/asset-lifecycle).
"""


def test_asset_lifecycle_end_to_end_and_isolation(client, customer_headers, technician_headers, admin_headers):
    # Register appliance as customer
    r_reg = client.post(
        '/api/asset-lifecycle/assets',
        headers=customer_headers,
        json={
            'category': 'AIR_CONDITIONER',
            'brand': 'LG',
            'model_number': 'LS-Q18YNZA',
            'purchase_date': '2021-04-01',
            'purchase_price_inr': 42000.0,
            'expected_lifespan_years': 8,
            'annual_kwh_baseline': 1100.0,
        },
    )
    assert r_reg.status_code == 201
    asset = r_reg.get_json()['data']
    asset_id = asset['id']
    assert asset['initial_pm']['status'] == 'SCHEDULED'

    # Ingest critical IoT fault telemetry -> reduces health score & auto-creates DUE_SOON PM
    r_tel = client.post(
        f'/api/asset-lifecycle/assets/{asset_id}/telemetry',
        headers=customer_headers,
        json={'error_code': 'E4', 'voltage_reading_v': 258.0, 'ambient_temp_c': 43.0},
    )
    assert r_tel.status_code == 201
    tel_data = r_tel.get_json()['data']
    assert tel_data['telemetry']['severity'] == 'CRITICAL'
    assert tel_data['triggered_pm']['priority'] == 'CRITICAL'
    assert tel_data['updated_health_score'] < 96

    # Evaluate BER repair vs replace
    r_eval = client.post(
        f'/api/asset-lifecycle/assets/{asset_id}/evaluate',
        headers=customer_headers,
        json={'proposed_repair_cost_inr': 14000.0, 'replacement_price_inr': 44000.0},
    )
    assert r_eval.status_code == 201
    assert r_eval.get_json()['data']['recommendation'] in {'REPLACE_RECOMMENDED', 'MONITOR_AND_PLAN'}

    # Non-owner technician cannot mutate customer asset -> 403
    r_forbid = client.patch(
        f'/api/asset-lifecycle/assets/{asset_id}/status',
        headers=technician_headers,
        json={'status': 'REPLACED'},
    )
    assert r_forbid.status_code == 403

    # Admin fleet overview & CSV export
    r_ov = client.get('/api/asset-lifecycle/overview', headers=admin_headers)
    assert r_ov.status_code == 200
    assert r_ov.get_json()['data']['total_assets'] >= 1

    r_csv = client.get('/api/asset-lifecycle/export.csv', headers=admin_headers)
    assert r_csv.status_code == 200
    assert 'asset_code' in r_csv.get_data(as_text=True)
