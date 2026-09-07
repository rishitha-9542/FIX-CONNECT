"""
FIXCONNECT - Doorstep Inspection & Estimate Tests
Verifies inspection record creation, estimate item breakdown, and Approve vs Defer logic.
"""

from backend.models import Booking


def test_inspection_submission(client):
    """Technician submits diagnostic findings with standard ₹199 inspection fee."""
    # BK-1003 is assigned to technician 3 (Imran Khan, User ID 6)
    imran_headers = {'X-User-Id': '6', 'X-User-Role': 'TECHNICIAN'}
    client.put('/api/bookings/BK-1003/status', json={'status': 'ON_THE_WAY'}, headers=imran_headers)
    client.put('/api/bookings/BK-1003/status', json={'status': 'ARRIVED'}, headers=imran_headers)
    client.put('/api/bookings/BK-1003/status', json={'status': 'INSPECTION_STARTED'}, headers=imran_headers)

    payload = {
        'booking_id': 'BK-1003',
        'diagnosed_problem': 'Dead LED Backlight Strip Array',
        'root_cause': 'Voltage surge damaged string 2 series LEDs.',
        'required_parts': 'Genuine Sony 55" LED Backlight Strips (Kit of 8)',
        'labor_details': 'Display disassembly in cleanroom mat and diode soldering'
    }
    res = client.post('/api/inspections', json=payload, headers=imran_headers)
    assert res.status_code == 201
    data = res.get_json()['data']
    assert data['inspection_fee'] == 199.00
    assert data['diagnosed_problem'] == 'Dead LED Backlight Strip Array'


def test_estimate_calculation(client, technician_headers):
    """Estimate sums parts + labor + ₹199 inspection fee."""
    payload = {
        'booking_id': 'BK-1001',
        'parts_cost': 6000.00,
        'labor_cost': 3000.00
    }
    res = client.post('/api/estimates', json=payload, headers=technician_headers)
    assert res.status_code == 201
    est = res.get_json()['data']
    # 6000 + 3000 + 199 = 9199
    assert est['total_amount'] == 9199.00
    assert est['inspection_fee'] == 199.00


def test_customer_approve_estimate(client, customer_headers):
    """Customer APPROVE moves booking to REPAIR_APPROVED."""
    res = client.post('/api/estimates/BK-1001/decision', json={'decision': 'APPROVE'}, headers=customer_headers)
    assert res.status_code == 200
    assert res.get_json()['data']['booking_status'] == 'REPAIR_APPROVED'


def test_customer_defer_estimate(client, customer_headers):
    """Customer DEFER moves booking to REPAIR_DEFERRED with ₹199 due."""
    res = client.post('/api/estimates/BK-1001/decision', json={'decision': 'DEFER'}, headers=customer_headers)
    assert res.status_code == 200
    data = res.get_json()['data']
    assert data['booking_status'] == 'REPAIR_DEFERRED'
    assert data['payable_amount'] == 199.00  # Only inspection fee
