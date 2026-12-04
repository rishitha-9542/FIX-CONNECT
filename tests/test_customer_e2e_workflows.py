"""
End-to-end Customer workflow tests: booking list API, ₹0 doorstep booking,
customer dashboard, profile update, completed repair review eligibility & submission.
"""

from datetime import date, timedelta
from backend.extensions import db
from backend.models import Booking, Technician


def test_customer_booking_list_and_review_portfolio_e2e(client, customer_headers, app):
    # 1. Profile read and update
    r_prof = client.get('/api/customer/profile', headers=customer_headers)
    assert r_prof.status_code == 200
    r_upd = client.put(
        '/api/customer/profile',
        headers=customer_headers,
        json={'name': 'Rishi Verified', 'area': 'Patamata', 'pincode': '520010'},
    )
    assert r_upd.status_code == 200
    assert r_upd.get_json()['data']['area'] == 'Patamata'

    # 2. Customer creates a zero-fee booking on an open tomorrow evening slot
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    r_book = client.post(
        '/api/bookings',
        headers=customer_headers,
        json={
            'device_category': 'Washing Machine',
            'device_model': 'Samsung EcoBubble',
            'problem_description': 'Drum fails to spin during rinse cycle',
            'booking_date': tomorrow,
            'time_slot': '05:00 PM - 07:00 PM',
            'customer_address': '402 Heights Patamata',
            'customer_area': 'Patamata',
            'customer_pincode': '520010',
        },
    )
    assert r_book.status_code == 201
    created_booking = r_book.get_json()['data']
    assert created_booking['booking_fee'] == 0.0
    assert created_booking['time_slot'] == 'EVENING'
    booking_id = created_booking['id']

    # 3. Participant booking list endpoint returns customer's bookings filtered by status
    r_list = client.get('/api/bookings?status=BOOKED', headers=customer_headers)
    assert r_list.status_code == 200
    listed = r_list.get_json()['data']['bookings']
    assert any(b['id'] == booking_id for b in listed)

    # 4. Mark booking COMPLETED cleanly to verify customer review portfolio
    with app.app_context():
        b = db.session.get(Booking, booking_id)
        b.status = 'COMPLETED'
        db.session.commit()

    r_port = client.get('/api/reviews/my-reviews', headers=customer_headers)
    assert r_port.status_code == 200
    port = r_port.get_json()['data']
    assert any(item['booking_id'] == booking_id for item in port['eligible_bookings'])

    # 5. Customer submits multi-factor review and recalculates technician rating
    r_rev = client.post(
        '/api/reviews',
        headers=customer_headers,
        json={
            'booking_id': booking_id,
            'rating': 5,
            'service_quality': 5,
            'behavior': 5,
            'timeliness': 4,
            'comment': 'Quick solenoid replacement with transparent pricing.',
        },
    )
    assert r_rev.status_code == 201

    r_port_after = client.get('/api/reviews/my-reviews', headers=customer_headers)
    assert r_port_after.status_code == 200
    port_after = r_port_after.get_json()['data']
    assert not any(item['booking_id'] == booking_id for item in port_after['eligible_bookings'])
    assert any(rev['booking_id'] == booking_id for rev in port_after['reviews'])

    # 6. Dashboard reflects updated profile and bookings
    r_dash = client.get('/api/customer/dashboard', headers=customer_headers)
    assert r_dash.status_code == 200
    assert r_dash.get_json()['data']['customer']['name'] == 'Rishi Verified'
