"""
FIXCONNECT - Internal Payment Tests
Verifies internal payment simulation, receipt generation, and zero external payment gateway dependency.
"""

from backend.models import Payment, Booking


def test_payment_for_deferred_repair(client):
    """Customer pays only ₹199 inspection fee when repair is deferred."""
    # BK-1004 is assigned to customer 3 (Anand Reddy, User 3) in seed
    anand_headers = {'X-User-Id': '3', 'X-User-Role': 'CUSTOMER'}
    payload = {
        'booking_id': 'BK-1004',
        'payment_method': 'UPI_SIMULATION'
    }
    res = client.post('/api/payments', json=payload, headers=anand_headers)
    assert res.status_code == 201
    data = res.get_json()['data']
    assert data['amount'] == 199.00
    assert data['payment_type'] == 'INSPECTION_ONLY'
    assert data['transaction_id'].startswith('TXN-FC-')


def test_payment_receipt_lookup(client, customer_headers):
    """Payment receipt can be retrieved using transaction ID."""
    # Seed payment TXN-FC-984210
    res = client.get('/api/payments/TXN-FC-984210', headers=customer_headers)
    assert res.status_code == 200
    data = res.get_json()['data']
    assert data['transaction_id'] == 'TXN-FC-984210'
    assert data['amount'] == 2199.00
    assert data['payment_type'] == 'FULL_REPAIR'
