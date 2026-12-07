"""
Unit & API integration tests for B2C Customer Tax Invoices (Domain 53).
"""

from backend.domains.b2c_invoices.validators import compute_invoice_totals


def test_invoice_totals_cap_inspection_fee_at_199():
    calc = compute_invoice_totals([
        {'line_type': 'INSPECTION_FEE', 'description': 'Diagnostic visit', 'unit_price_inr': 350.0, 'qty': 1, 'tax_rate_pct': 18.0},
        {'line_type': 'LABOR', 'description': 'Coil flush', 'unit_price_inr': 801.0, 'qty': 1, 'tax_rate_pct': 18.0},
    ])
    assert calc['subtotal_inr'] == 1000.0
    assert calc['cgst_inr'] == 90.0 and calc['sgst_inr'] == 90.0
    assert calc['grand_total_inr'] == 1180.0


def test_b2c_invoice_generate_send_and_credit_note(client, admin_headers, customer_headers):
    r_inv = client.post(
        '/api/b2c-invoices/generate',
        headers=customer_headers,
        json={
            'booking_id': 710,
            'customer_id': 1,
            'place_of_supply_state': 'KA',
            'lines': [
                {'line_type': 'LABOR', 'description': 'Compressor swap', 'unit_price_inr': 1000.0, 'qty': 1, 'tax_rate_pct': 18.0},
            ],
        },
    )
    assert r_inv.status_code == 201
    inv_id = r_inv.get_json()['data']['invoice']['id']
    assert r_inv.get_json()['data']['invoice']['grand_total_inr'] == 1180.0

    r_send = client.post(
        f'/api/b2c-invoices/{inv_id}/send',
        headers=customer_headers,
        json={'channel': 'EMAIL', 'recipient': 'arjun@fixconnect.local'},
    )
    assert r_send.status_code == 201

    r_cn = client.post(
        f'/api/b2c-invoices/{inv_id}/credit-note',
        headers=admin_headers,
        json={'refund_amount_inr': 180.0, 'reason': 'Service goodwill waiver'},
    )
    assert r_cn.status_code == 201 and r_cn.get_json()['data']['invoice']['status'] == 'CREDITED'
