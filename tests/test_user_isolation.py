"""
FIXCONNECT - Multi-User Registration, Authentication & Data Isolation Test Suite
Verifies that real user names appear everywhere, sessions are authenticated,
and users only have access to their own private bookings and profile data.
STRICT ZERO MOCK NAMES.
"""

from datetime import date, timedelta
import pytest
from backend.app import create_app
from backend.extensions import db, password_hasher
from backend.models import User, Technician, Customer, Booking


@pytest.fixture
def app_instance():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        tech_user = User(
            email='tech_iso@fixconnect.local',
            password_hash=password_hasher.hash_password('TechSecure123'),
            role='TECHNICIAN',
            phone='9848099001',
            status='ACTIVE'
        )
        db.session.add(tech_user)
        db.session.flush()
        db.session.add(Technician(
            user_id=tech_user.id,
            name='Ravi Kumar',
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


def test_multi_user_registration_and_name_binding(client):
    """
    CRITICAL USER TEST:
    Verifies that registering 'Rishi' and logging in renders 'Rishi',
    NOT 'Vivek' or any hardcoded placeholder.
    """
    # 1. Register User 1: Rishi
    rishi_payload = {
        'name': 'Rishi',
        'email': 'rishi@fixconnect.local',
        'password': 'password123',
        'phone': '9848011111',
        'address': 'Flat 101, Krishna Towers',
        'area': 'Benz Circle',
        'city': 'Vijayawada',
        'pincode': '520010'
    }
    res = client.post('/api/auth/register/customer', json=rishi_payload)
    assert res.status_code == 201
    data = res.get_json()['data']
    assert data['customer']['name'] == 'Rishi'
    assert data['user']['email'] == 'rishi@fixconnect.local'

    # 2. Check /api/auth/me for Rishi
    me_res = client.get('/api/auth/me')
    assert me_res.status_code == 200
    me_data = me_res.get_json()['data']
    assert me_data['profile']['name'] == 'Rishi'
    assert me_data['user']['role'] == 'CUSTOMER'

    # 3. Check customer dashboard for Rishi
    dash_res = client.get('/api/customer/dashboard')
    assert dash_res.status_code == 200
    dash_data = dash_res.get_json()['data']
    # CRITICAL: The dashboard must return 'Rishi', NOT 'Vivek'
    assert dash_data['customer']['name'] == 'Rishi'
    assert dash_data['kpis']['active_bookings_count'] == 0
    assert len(dash_data['recent_bookings']) == 0

    # 4. Logout Rishi
    logout_res = client.post('/api/auth/logout')
    assert logout_res.status_code == 200

    # 5. Verify direct dashboard access is rejected after logout
    unauth_res = client.get('/api/customer/dashboard')
    assert unauth_res.status_code == 401

    # 6. Register User 2: Priya Patel
    priya_payload = {
        'name': 'Priya Patel',
        'email': 'priya.patel@fixconnect.local',
        'password': 'password123',
        'phone': '9848022222',
        'address': 'Plot 45, Governorpet Main Road',
        'area': 'Governorpet',
        'city': 'Vijayawada',
        'pincode': '520002'
    }
    res2 = client.post('/api/auth/register/customer', json=priya_payload)
    assert res2.status_code == 201

    # 7. Check Priya's dashboard: must say 'Priya Patel', NOT 'Rishi' and NOT 'Vivek'
    priya_dash = client.get('/api/customer/dashboard')
    assert priya_dash.status_code == 200
    p_data = priya_dash.get_json()['data']
    assert p_data['customer']['name'] == 'Priya Patel'
    assert p_data['customer']['area'] == 'Governorpet'


def test_customer_data_isolation(client, app_instance):
    """
    Verifies that Customer B CANNOT view or access Customer A's bookings or estimates.
    """
    # Register Customer A (Anjali)
    client.post('/api/auth/register/customer', json={
        'name': 'Anjali Reddy',
        'email': 'anjali@fixconnect.local',
        'password': 'password123',
        'phone': '9848033333'
    })
    # Create booking for Anjali
    book_res = client.post('/api/bookings', json={
        'device_type': 'Washing Machine',
        'category': 'Washing Machine',
        'symptom': 'Water not draining',
        'booking_date': (date.today() + timedelta(days=2)).isoformat(),
        'time_slot': '09:00 AM - 11:00 AM',
        'address': 'Benz Circle',
        'pincode': '520010'
    })
    assert book_res.status_code == 201

    dash_anjali = client.get('/api/customer/dashboard').get_json()['data']
    assert dash_anjali['kpis']['active_bookings_count'] == 1
    anjali_booking_id = dash_anjali['recent_bookings'][0]['id']

    # Logout Anjali
    client.post('/api/auth/logout')

    # Register Customer B (Kiran)
    client.post('/api/auth/register/customer', json={
        'name': 'Kiran Kumar',
        'email': 'kiran@fixconnect.local',
        'password': 'password123',
        'phone': '9848044444'
    })

    # Verify Kiran sees 0 bookings
    dash_kiran = client.get('/api/customer/dashboard').get_json()['data']
    assert dash_kiran['customer']['name'] == 'Kiran Kumar'
    assert dash_kiran['kpis']['active_bookings_count'] == 0
    assert len(dash_kiran['recent_bookings']) == 0

    # Kiran must not see Anjali's booking in his list
    kiran_booking_ids = [b['id'] for b in dash_kiran['recent_bookings']]
    assert anjali_booking_id not in kiran_booking_ids


def test_role_based_access_protection(client):
    """
    Verifies that customer session cannot call technician or admin endpoints,
    and unauthenticated requests are strictly rejected.
    """
    # Unauthenticated attempts
    assert client.get('/api/customer/dashboard').status_code == 401
    assert client.get('/api/technician/dashboard').status_code == 401
    assert client.get('/api/admin/dashboard').status_code == 401

    # Login as Customer
    client.post('/api/auth/register/customer', json={
        'name': 'Test Cust',
        'email': 'testcust@fixconnect.local',
        'password': 'password123',
        'phone': '9848055555'
    })

    # Customer accessing technician dashboard -> 403 Forbidden
    tech_resp = client.get('/api/technician/dashboard')
    assert tech_resp.status_code == 403

    # Customer accessing admin dashboard -> 403 Forbidden
    admin_resp = client.get('/api/admin/dashboard')
    assert admin_resp.status_code == 403
