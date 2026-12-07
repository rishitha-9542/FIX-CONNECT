"""
API integration tests for Domain 33 (/api/gst-compliance).
"""


def test_gst_compliance_invoice_itc_and_gstr1_flow(client, admin_headers, customer_headers):
    # Non-admin blocked from compliance endpoints
    assert client.get('/api/gst-compliance/overview', headers=customer_headers).status_code == 403

    r_cat = client.post(
        '/api/gst-compliance/catalog',
        headers=admin_headers,
        json={'code': '998717', 'code_type': 'SAC', 'description': 'Household appliance repair services', 'gst_rate_pct': 18.0},
    )
    assert r_cat.status_code == 201

    # Issue intra-state B2C invoice
    r_inv1 = client.post(
        '/api/gst-compliance/invoices',
        headers=admin_headers,
        json={'booking_id': 'BK-GST-1', 'filing_period': '2026-12', 'taxable_value_inr': 1000.0, 'recipient_state_code': '37'},
    )
    assert r_inv1.status_code == 201
    d1 = r_inv1.get_json()['data']
    assert d1['cgst_inr'] == 90.0 and d1['sgst_inr'] == 90.0

    # Issue inter-state B2B invoice using Karnataka GSTIN (state 29)
    r_inv2 = client.post(
        '/api/gst-compliance/invoices',
        headers=admin_headers,
        json={'booking_id': 'BK-GST-2', 'filing_period': '2026-12', 'taxable_value_inr': 2000.0, 'recipient_gstin': '29ABCDE1234F1Z2'},
    )
    assert r_inv2.status_code == 201
    d2 = r_inv2.get_json()['data']
    assert d2['supply_category'] == 'B2B' and d2['igst_inr'] == 360.0

    # Claim ITC credit then compile GSTR-1 batch
    r_itc = client.post(
        '/api/gst-compliance/itc-adjustments',
        headers=admin_headers,
        json={'filing_period': '2026-12', 'vendor_gstin': '37AABCV1234M1Z9', 'source_po_ref': 'PO-2026-09', 'eligible_itc_inr': 140.0},
    )
    assert r_itc.status_code == 201

    r_batch = client.post('/api/gst-compliance/gstr1/compile', headers=admin_headers, json={'filing_period': '2026-12'})
    assert r_batch.status_code == 201
    b_data = r_batch.get_json()['data']
    assert b_data['invoice_count'] == 2
    assert b_data['b2b_count'] == 1

    r_ov = client.get('/api/gst-compliance/overview?filing_period=2026-12', headers=admin_headers)
    assert r_ov.status_code == 200
    assert r_ov.get_json()['data']['net_cash_payable_inr'] == 400.0
