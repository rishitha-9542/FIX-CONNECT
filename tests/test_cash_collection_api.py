"""
API integration tests for Domain 44 (/api/cash-collection).
"""


def test_cod_float_cap_block_and_deposit_shortfall_unblock(client, admin_headers, technician_headers):
    r_lim = client.post(
        '/api/cash-collection/float-limit',
        headers=admin_headers,
        json={'technician_id': 4, 'max_cash_hold_inr': 1500.0},
    )
    assert r_lim.status_code == 201

    r_col1 = client.post(
        '/api/cash-collection/collect',
        headers=technician_headers,
        json={'booking_id': 901, 'technician_id': 4, 'amount_inr': 1600.0},
    )
    assert r_col1.status_code == 201
    assert r_col1.get_json()['data']['float_limit']['dispatch_blocked'] is True

    # Next cash collection blocked until deposit
    r_col2 = client.post(
        '/api/cash-collection/collect',
        headers=technician_headers,
        json={'booking_id': 902, 'technician_id': 4, 'amount_inr': 500.0},
    )
    assert r_col2.status_code == 422

    # Deposit with INR 100 shortfall unblocks float and creates shortfall adjustment
    r_dep = client.post(
        '/api/cash-collection/deposit',
        headers=technician_headers,
        json={'technician_id': 4, 'deposited_inr': 1500.0, 'deposit_channel': 'UPI_QR'},
    )
    assert r_dep.status_code == 201
    dep = r_dep.get_json()['data']
    assert dep['batch']['verified_status'] == 'DISCREPANCY'
    assert dep['shortfall_adjustment']['shortfall_inr'] == 100.0
    assert dep['float_limit']['dispatch_blocked'] is False
