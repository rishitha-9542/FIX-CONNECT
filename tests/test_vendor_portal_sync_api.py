"""
API integration tests for Domain 40 (/api/vendor-sync).
"""


def test_vendor_catalog_substitution_reserve_release_and_three_way_match(client, admin_headers, technician_headers):
    # Primary SKU out of stock, alternate SKU stocked within 10% price delta
    r_p = client.post(
        '/api/vendor-sync/catalog',
        headers=admin_headers,
        json={
            'sku_code': 'CMP-PRI-01',
            'vendor_name': 'Apex Spares',
            'part_name': 'Dual Rotary Compressor',
            'device_category': 'AIR_CONDITIONER',
            'unit_cost_inr': 4000.0,
            'available_qty': 0,
            'lead_time_days': 3,
        },
    )
    assert r_p.status_code == 201

    r_a = client.post(
        '/api/vendor-sync/catalog',
        headers=admin_headers,
        json={
            'sku_code': 'CMP-ALT-02',
            'vendor_name': 'Delta HVAC Parts',
            'part_name': 'Rotary Compressor OEM Eq',
            'device_category': 'AIR_CONDITIONER',
            'unit_cost_inr': 4300.0,
            'available_qty': 5,
            'lead_time_days': 1,
        },
    )
    assert r_a.status_code == 201

    r_sub = client.post(
        '/api/vendor-sync/substitutions',
        headers=admin_headers,
        json={'primary_sku': 'CMP-PRI-01', 'alternate_sku': 'CMP-ALT-02', 'price_delta_limit_pct': 10.0, 'auto_approve': True},
    )
    assert r_sub.status_code == 201

    r_res = client.post(
        '/api/vendor-sync/reservations',
        headers=technician_headers,
        json={'booking_id': 77, 'sku_code': 'CMP-PRI-01', 'qty': 2},
    )
    assert r_res.status_code == 201
    res_data = r_res.get_json()['data']
    assert res_data['fulfilled_sku'] == 'CMP-ALT-02'
    assert res_data['substituted_from'] == 'CMP-PRI-01'
    resv_id = res_data['reservation']['id']

    # Release restores alternate stock back to 5
    r_rel = client.post(f'/api/vendor-sync/reservations/{resv_id}/release', headers=technician_headers)
    assert r_rel.status_code == 200 and r_rel.get_json()['data']['status'] == 'RELEASED'

    # 3-Way invoice match with excess overcharge goes to HOLD_FOR_REVIEW
    r_m = client.post(
        '/api/vendor-sync/three-way-match',
        headers=admin_headers,
        json={'po_number': 'PO-2026-991', 'po_amount_inr': 8600.0, 'grn_amount_inr': 8600.0, 'invoice_amount_inr': 9500.0},
    )
    assert r_m.status_code == 201
    assert r_m.get_json()['data']['audit']['match_status'] == 'HOLD_FOR_REVIEW'

    r_ov = client.get('/api/vendor-sync/overview', headers=admin_headers)
    assert r_ov.status_code == 200
    assert r_ov.get_json()['data']['kpis']['held_invoices'] == 1
