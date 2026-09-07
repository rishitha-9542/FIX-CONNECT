"""
FIXCONNECT - Authentication & RBAC Tests
Verifies registration, password hashing, session tokens, and role restrictions.
"""

from backend.extensions import password_hasher
from backend.models import User


def test_customer_registration_success(client):
    """Customer registration with valid fields returns 201."""
    payload = {
        'name': 'Rajesh Varma',
        'email': 'rajesh.varma@test.com',
        'phone': '+91 98481 99999',
        'password': 'SecurePassword123',
        'address': 'Door 4-10, MG Road',
        'area': 'Labbipet',
        'city': 'Vijayawada',
        'district': 'Krishna',
        'state': 'Andhra Pradesh',
        'pincode': '520010'
    }
    res = client.post('/api/auth/register/customer', json=payload)
    assert res.status_code == 201
    data = res.get_json()
    assert data['success'] is True
    assert data['data']['user']['email'] == 'rajesh.varma@test.com'
    assert data['data']['user']['role'] == 'CUSTOMER'


def test_customer_registration_duplicate_email(client):
    """Duplicate email is rejected with 400."""
    payload = {
        'name': 'Duplicate User',
        'email': 'vivek@fixconnect.local',  # Already in seed
        'phone': '+91 98489 00000',
        'password': 'Password123',
        'pincode': '520010'
    }
    res = client.post('/api/auth/register/customer', json=payload)
    assert res.status_code == 400
    assert "already exists" in res.get_json()['message']


def test_login_success(client):
    """Valid credentials successfully authenticate user."""
    res = client.post('/api/auth/login', json={
        'email': 'vivek@fixconnect.local',
        'password': 'password123'
    })
    assert res.status_code == 200
    data = res.get_json()
    assert data['success'] is True
    assert data['data']['user']['role'] == 'CUSTOMER'


def test_login_invalid_password(client):
    """Invalid password returns 401 Unauthorized."""
    res = client.post('/api/auth/login', json={
        'email': 'vivek@fixconnect.local',
        'password': 'wrongpassword'
    })
    assert res.status_code == 401
    assert res.get_json()['success'] is False


def test_password_hashing_security():
    """Passwords are never stored in plain text."""
    plain = "MySecret123"
    hashed = password_hasher.hash_password(plain)
    assert hashed != plain
    assert password_hasher.verify_password(plain, hashed) is True
    assert password_hasher.verify_password("wrong", hashed) is False


def test_rbac_access_denial(client, customer_headers):
    """Customer role cannot access Admin dashboard (returns 403)."""
    res = client.get('/api/admin/dashboard', headers=customer_headers)
    assert res.status_code == 403
    assert "not authorized" in res.get_json()['message']
