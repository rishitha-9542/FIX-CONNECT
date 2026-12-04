"""
FIXCONNECT - Booking Workflow & State Machine Tests
Verifies ₹0 booking fee rule, double-booking prevention, and 10-stage sequential state transitions.
"""

from datetime import date, timedelta
from backend.services.booking_service import BookingService
from backend.models import Booking


def test_booking_creation_zero_fee(client, customer_headers):
    """Booking creation enforces strictly ₹0.00 booking fee."""
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    payload = {
        'technician_id': 1,
        'device_category': 'Washing Machine',
        'device_brand': 'LG',
        'device_model': 'Inverter 7kg',
        'problem_description': 'Water leaking from bottom during spin',
        'booking_date': tomorrow,
        'time_slot': 'EVENING',
        'address': 'Flat 201, Lotus Apts, Labbipet',
        'area': 'Labbipet',
        'pincode': '520010',
        'latitude': 16.5062,
        'longitude': 80.6480
    }
    res = client.post('/api/bookings', json=payload, headers=customer_headers)
    assert res.status_code == 201
    data = res.get_json()
    assert data['success'] is True
    booking = data['data']
    assert booking['booking_fee'] == 0.00
    assert booking['status'] == 'BOOKED'


def test_double_booking_prevention(client, customer_headers):
    """Technician cannot be double-booked for the exact same date and time slot."""
    target_date = (date.today() + timedelta(days=3)).isoformat()
    payload = {
        'technician_id': 2,
        'device_category': 'Refrigerator',
        'problem_description': 'Not cooling at all',
        'booking_date': target_date,
        'time_slot': 'MORNING',
        'address': 'Test address',
        'area': 'Benz Circle',
        'pincode': '520010',
        'latitude': 16.5062,
        'longitude': 80.6480
    }
    # First booking succeeds
    res1 = client.post('/api/bookings', json=payload, headers=customer_headers)
    assert res1.status_code == 201

    # Second booking for same tech, date, and slot must be blocked
    res2 = client.post('/api/bookings', json=payload, headers=customer_headers)
    assert res2.status_code == 400
    assert "already has a confirmed booking" in res2.get_json()['message']


def test_valid_status_transition_sequence(client):
    """Booking advances sequentially through states for its assigned technician."""
    # BK-1003 is assigned to Technician 3 (Imran Khan, User ID 6) and ACCEPTED in seed data
    imran_headers = {'X-User-Id': '6', 'X-User-Role': 'TECHNICIAN'}
    res = client.put('/api/bookings/BK-1003/status', json={'status': 'ON_THE_WAY'}, headers=imran_headers)
    assert res.status_code == 200
    assert res.get_json()['data']['status'] == 'ON_THE_WAY'

    res2 = client.put('/api/bookings/BK-1003/status', json={'status': 'ARRIVED'}, headers=imran_headers)
    assert res2.status_code == 200
    assert res2.get_json()['data']['status'] == 'ARRIVED'


def test_invalid_status_transition_rejected(client):
    """Invalid jumps (e.g. ACCEPTED directly to COMPLETED) are rejected."""
    # BK-1003 is assigned to Technician 3 (Imran Khan, User ID 6) and ACCEPTED in seed data
    imran_headers = {'X-User-Id': '6', 'X-User-Role': 'TECHNICIAN'}
    res = client.put('/api/bookings/BK-1003/status', json={'status': 'COMPLETED'}, headers=imran_headers)
    assert res.status_code == 400
    assert "Invalid transition" in res.get_json()['message']
