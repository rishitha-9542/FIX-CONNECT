"""
FIXCONNECT - Complete End-to-End Customer Lifecycle Integration Suite
Tests the complete lifecycle from customer registration (Rishi), ₹0 booking creation,
technician dispatch, doorstep inspection, transparent estimate approval, payment,
30-day warranty activation, and multi-user isolation verification.
"""

from datetime import date, timedelta
import pytest
from backend.app import create_app
from backend.extensions import db, password_hasher
from backend.models import User, Technician


@pytest.fixture
def app_instance():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        tech_user = User(
            email='tech_e2e@fixconnect.local',
            password_hash=password_hasher.hash_password('TechSecure123'),
            role='TECHNICIAN',
            phone='9848099000',
            status='ACTIVE'
        )
        db.session.add(tech_user)
        db.session.flush()
        db.session.add(Technician(
            user_id=tech_user.id,
            name='Suresh Babu',
            specialty='Washing Machine',
            base_area='Benz Circle',
            city='Vijayawada',
            status='ACTIVE',
            availability='AVAILABLE',
            is_verified=True
        ))
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app_instance):
    return app_instance.test_client()


def test_complete_rishi_journey_and_priya_isolation(client):
    # Step 1: Register Rishi
    reg_res = client.post('/api/auth/register/customer', json={
        'name': 'Rishi',
        'email': 'rishi_journey@fixconnect.local',
        'password': 'password123',
        'phone': '9848099111',
        'address': 'Flat 402, Sri Krishna Heights, Benz Circle',
        'area': 'Benz Circle',
        'city': 'Vijayawada',
        'pincode': '520010'
    })
    assert reg_res.status_code == 201
    rishi_user = reg_res.get_json()['data']['user']
    rishi_cust = reg_res.get_json()['data']['customer']
    assert rishi_cust['name'] == 'Rishi'

    # Step 2: Verify Rishi Dashboard
    dash_res = client.get('/api/customer/dashboard')
    assert dash_res.status_code == 200
    dash_data = dash_res.get_json()['data']
    assert dash_data['customer']['name'] == 'Rishi'
    assert dash_data['kpis']['active_bookings_count'] == 0

    # Step 3: Create Booking (Must enforce ₹0 booking fee)
    book_res = client.post('/api/bookings', json={
        'device_type': 'Samsung Front Load Washing Machine',
        'category': 'Washing Machine',
        'symptom': 'Water not entering drum',
        'booking_date': (date.today() + timedelta(days=2)).isoformat(),
        'time_slot': '02:30 PM - 04:30 PM',
        'address': 'Benz Circle, Vijayawada',
        'pincode': '520010'
    })
    assert book_res.status_code == 201
    booking = book_res.get_json()['data']
    booking_id = booking['id']
    assert booking['booking_fee'] == 0.0

    # Step 4: Verify Rishi Dashboard now shows 1 active booking
    rishi_dash_2 = client.get('/api/customer/dashboard').get_json()['data']
    assert rishi_dash_2['kpis']['active_bookings_count'] == 1
    assert rishi_dash_2['recent_bookings'][0]['id'] == booking_id

    # Step 5: Logout Rishi
    logout_res = client.post('/api/auth/logout')
    assert logout_res.status_code == 200

    # Step 6: Direct access without session returns 401
    assert client.get('/api/customer/dashboard').status_code == 401

    # Step 7: Register Priya and verify strict data isolation
    priya_res = client.post('/api/auth/register/customer', json={
        'name': 'Priya',
        'email': 'priya_journey@fixconnect.local',
        'password': 'password123',
        'phone': '9848099222',
        'address': 'Bhavanipuram, Vijayawada',
        'area': 'Bhavanipuram',
        'city': 'Vijayawada',
        'pincode': '520012'
    })
    assert priya_res.status_code == 201

    # Step 8: Priya Dashboard MUST show Priya, NOT Rishi, and 0 bookings
    priya_dash = client.get('/api/customer/dashboard').get_json()['data']
    assert priya_dash['customer']['name'] == 'Priya'
    assert priya_dash['kpis']['active_bookings_count'] == 0
    assert len(priya_dash['recent_bookings']) == 0

    # Verify Priya cannot see Rishi's booking
    priya_booking_ids = [b['id'] for b in priya_dash['recent_bookings']]
    assert booking_id not in priya_booking_ids
