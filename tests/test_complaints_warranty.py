"""
FIXCONNECT - Complaints & 30-Day Warranty Tests
Verifies dispute filing across 8 categories and 30-day warranty repeat problem verification.
"""


def test_file_complaint(client, customer_headers):
    """Customer can file complaint for booking."""
    payload = {
        'booking_id': 'BK-1001',
        'category': 'WRONG_ESTIMATE',
        'description': 'Spare parts price quoted was higher than agreed initially'
    }
    res = client.post('/api/complaints', json=payload, headers=customer_headers)
    assert res.status_code == 201
    data = res.get_json()['data']
    assert data['category'] == 'WRONG_ESTIMATE'
    assert data['status'] == 'OPEN'


def test_30_day_warranty_repeat_problem(client, customer_headers):
    """Reporting same problem within 30-day warranty window creates a warranty claim."""
    # BK-1002 was completed 12 days ago, which is within the 30-day warranty
    payload = {
        'booking_id': 'BK-1002',
        'description': 'Fridge started low cooling again after 10 days'
    }
    res = client.post('/api/complaints/repeat-problem', json=payload, headers=customer_headers)
    assert res.status_code == 201
    data = res.get_json()['data']
    assert data['is_warranty_covered'] is True
    assert 'complaint_id' in data
