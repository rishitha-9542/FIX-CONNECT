"""
Unit & API integration tests for Service Catalog v2 (Domain 59).
"""

from backend.domains.service_catalog_v2.validators import compute_bundle_pricing


def test_bundle_pricing_zero_booking_fee():
    res = compute_bundle_pricing([(600.0, 2), (800.0, 1)], 20.0)
    assert res['booking_fee_inr'] == 0.0
    assert res['list_total_inr'] == 2000.0
    assert res['savings_inr'] == 400.0
    assert res['net_payable_inr'] == 1600.0


def test_catalog_v2_package_inspection_cap_bundle_and_booking(client, admin_headers, customer_headers):
    # Inspection fee > INR 199 fails 422
    r_bad = client.post(
        '/api/catalog-v2/packages',
        headers=admin_headers,
        json={'device_category': 'AIR_CONDITIONER', 'package_name': 'Overpriced Visit', 'base_rate_inr': 500.0, 'inspection_fee_inr': 299.0},
    )
    assert r_bad.status_code == 422

    r_p1 = client.post(
        '/api/catalog-v2/packages',
        headers=admin_headers,
        json={'package_code': 'AC-JET-59', 'device_category': 'AIR_CONDITIONER', 'package_name': 'Split AC Jet Clean', 'base_rate_inr': 600.0, 'inspection_fee_inr': 199.0},
    )
    assert r_p1.status_code == 201
    p1_id = r_p1.get_json()['data']['id']

    r_bnd = client.post(
        '/api/catalog-v2/bundles',
        headers=admin_headers,
        json={'bundle_code': 'TWIN-AC-59', 'bundle_name': 'Twin AC Tuneup Combo', 'season_tag': 'SUMMER', 'discount_pct': 20.0, 'items': [{'package_id': p1_id, 'qty': 2}]},
    )
    assert r_bnd.status_code == 201
    bnd_id = r_bnd.get_json()['data']['id']

    r_book = client.post(f'/api/catalog-v2/bundles/{bnd_id}/book', headers=customer_headers, json={'customer_id': 1})
    assert r_book.status_code == 201
    data = r_book.get_json()['data']
    assert data['pricing']['booking_fee_inr'] == 0.0
    assert data['order']['net_payable_inr'] == 960.0
