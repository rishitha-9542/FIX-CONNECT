"""
API integration tests for Warehouse Transfers (Domain 61).
"""


def test_warehouse_transfer_dispatch_and_discrepancy_audit(client, admin_headers, technician_headers):
    r_b = client.post(
        '/api/warehouse-transfers/balances',
        headers=admin_headers,
        json={'hub_code': 'BLR-CEN', 'sku_code': 'PCB-LG-61', 'qty_on_hand': 20, 'reorder_floor': 5},
    )
    assert r_b.status_code == 201

    r_d = client.post(
        '/api/warehouse-transfers/dispatch',
        headers=admin_headers,
        json={'source_hub_code': 'BLR-CEN', 'dest_hub_code': 'BLR-SOUTH', 'sku_code': 'PCB-LG-61', 'qty_requested': 6, 'vehicle_no': 'KA05FC1001'},
    )
    assert r_d.status_code == 201
    tid = r_d.get_json()['data']['transfer']['id']

    # Receive 5 instead of 6 -> DISCREPANCY with variance -1
    r_rec = client.post(
        f'/api/warehouse-transfers/transfers/{tid}/receive',
        headers=technician_headers,
        json={'qty_received': 5},
    )
    assert r_rec.status_code == 200
    res = r_rec.get_json()['data']
    assert res['transfer']['status'] == 'DISCREPANCY'
    assert res['audit']['variance_qty'] == -1
    assert res['dest_balance']['qty_on_hand'] == 5
