"""
API integration tests for Domain 48 (/api/spare-returns).
"""


def test_spare_returns_rma_hub_grading_credit_and_vendor_claim(client, admin_headers, technician_headers):
    r_rma = client.post(
        '/api/spare-returns/rmas',
        headers=technician_headers,
        json={'technician_id': 4, 'sku_code': 'PCB-WH-800', 'qty_returned': 2, 'original_unit_cost_inr': 1500.0, 'return_reason': 'DEFECTIVE_DOA'},
    )
    assert r_rma.status_code == 201
    rma_id = r_rma.get_json()['data']['id']

    r_insp = client.post(
        f'/api/spare-returns/rmas/{rma_id}/inspect',
        headers=admin_headers,
        json={'condition_grade': 'B_OPEN_BOX', 'vendor_name': 'Apex Spares'},
    )
    assert r_insp.status_code == 201
    res = r_insp.get_json()['data']
    assert res['credit_memo']['net_credit_inr'] == 3000.0
    assert res['vendor_claim']['claim_status'] == 'OPEN'
