"""
API integration tests for Domain 39 (/api/pricing-rules).
"""


def test_pricing_rule_override_voucher_and_simulation_api(client, admin_headers, customer_headers):
    r_rule = client.post(
        '/api/pricing-rules/rules',
        headers=admin_headers,
        json={
            'rule_code': 'DPR-BLR-AC',
            'zone_code': 'BLR-SOUTH',
            'device_category': 'AIR_CONDITIONER',
            'season_tag': 'SUMMER_PEAK',
            'time_band': 'EVENING_PEAK',
            'multiplier': 1.4,
            'flat_rebate_inr': 0.0,
            'max_inspection_fee_inr': 199.0,
            'priority_order': 10,
        },
    )
    assert r_rule.status_code == 201

    r_voucher = client.post(
        '/api/pricing-rules/vouchers',
        headers=admin_headers,
        json={
            'voucher_code': 'SENIOR15',
            'beneficiary_segment': 'SENIOR_CITIZEN',
            'discount_pct': 15.0,
            'max_discount_inr': 250.0,
            'min_labor_inr': 500.0,
        },
    )
    assert r_voucher.status_code == 201

    # Emergency admin surge cap limits effective multiplier from 1.4x down to 1.15x
    r_ovr = client.post(
        '/api/pricing-rules/overrides',
        headers=admin_headers,
        json={'zone_code': 'BLR-SOUTH', 'capped_multiplier': 1.15, 'reason': 'Heatwave consumer protection cap'},
    )
    assert r_ovr.status_code == 201

    r_sim = client.post(
        '/api/pricing-rules/simulate',
        headers=customer_headers,
        json={
            'zone_code': 'BLR-SOUTH',
            'device_category': 'AIR_CONDITIONER',
            'season_tag': 'SUMMER_PEAK',
            'time_band': 'EVENING_PEAK',
            'base_labor_inr': 1000.0,
            'inspection_fee_inr': 450.0,
            'voucher_code': 'SENIOR15',
        },
    )
    assert r_sim.status_code == 201
    data = r_sim.get_json()['data']
    assert data['breakdown']['booking_fee_inr'] == 0.0
    assert data['breakdown']['inspection_fee_inr'] == 199.0
    assert data['breakdown']['applied_multiplier'] == 1.15

    r_ov = client.get('/api/pricing-rules/overview', headers=admin_headers)
    assert r_ov.status_code == 200
    assert r_ov.get_json()['data']['kpis']['quotes_simulated'] == 1
