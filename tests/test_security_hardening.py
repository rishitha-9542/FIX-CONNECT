"""
FIXCONNECT - Security Hardening Regression Suite
Verifies fixes for authentication bypasses, hardcoded passwords, static file exposure,
CORS/production validation, IDOR/BOLA protections, ID mismatches, and audit isolation.
"""

import os
import pytest
from backend.app import create_app
from backend.config import Config, DevelopmentConfig, ProductionConfig
from backend.services.audit_service import AuditService


def test_x_user_id_header_rejected_when_test_header_disabled(app, client):
    """X-User-Id bypass must be rejected outside explicit test-header opt-in."""
    prev = app.config.get('ALLOW_TEST_HEADER_AUTH')
    app.config['ALLOW_TEST_HEADER_AUTH'] = False
    try:
        res = client.get('/api/customer/dashboard', headers={'X-User-Id': '1'})
        assert res.status_code == 401
    finally:
        app.config['ALLOW_TEST_HEADER_AUTH'] = prev


def test_default_configs_disable_test_header_auth():
    assert Config.ALLOW_TEST_HEADER_AUTH is False
    assert DevelopmentConfig.ALLOW_TEST_HEADER_AUTH is False
    assert ProductionConfig.ALLOW_TEST_HEADER_AUTH is False


def test_hardcoded_fallback_passwords_rejected(client):
    """Hardcoded backdoor passwords must not authenticate seeded accounts."""
    attempts = [
        ('admin@fixconnect.com', 'adminsecret2026'),
        ('ravi.kumar@fixconnect.pro', 'techpass123'),
        ('vivek@fixconnect.local', 'secret123'),
    ]
    for email, bad_pwd in attempts:
        res = client.post('/api/auth/login', json={'email': email, 'password': bad_pwd})
        assert res.status_code == 401
        assert res.get_json()['success'] is False


def test_jwt_bearer_token_auth_and_tamper_rejection(client):
    """Login issues a valid JWT Bearer token and tampered tokens are rejected."""
    login_res = client.post('/api/auth/login', json={
        'email': 'vivek@fixconnect.local',
        'password': 'password123'
    })
    assert login_res.status_code == 200
    token = login_res.get_json()['data']['access_token']
    assert isinstance(token, str) and len(token) > 20

    # Clear session cookie and authenticate strictly via Bearer token
    client.post('/api/auth/logout')
    me_res = client.get('/api/auth/me', headers={'Authorization': f'Bearer {token}'})
    assert me_res.status_code == 200
    assert me_res.get_json()['data']['user']['email'] == 'vivek@fixconnect.local'

    tampered = client.get('/api/auth/me', headers={'Authorization': f'Bearer {token}tampered'})
    assert tampered.status_code == 401


def test_static_file_exposure_blocked(client):
    """Sensitive root, backend, database, and hidden files must never be served."""
    blocked_paths = [
        '/app.py',
        '/backend/config.py',
        '/database/fixconnect.db',
        '/database/audit_logs/secure_audit_chain.jsonl',
        '/.gitignore',
        '/README.md',
        '/../backend/config.py',
    ]
    for path in blocked_paths:
        res = client.get(path)
        assert res.status_code == 404, f"Expected 404 for {path}, got {res.status_code}"

    assert client.get('/').status_code == 200
    assert client.get('/auth/customer-login.html').status_code == 200


def test_cors_no_wildcard_and_production_validation(client, monkeypatch):
    """CORS must not emit wildcard '*' with credentials, and prod requires env secrets."""
    res = client.get('/api/ai/taxonomy', headers={'Origin': 'https://evil.example'})
    assert res.headers.get('Access-Control-Allow-Origin') != '*'

    monkeypatch.delenv('SECRET_KEY', raising=False)
    monkeypatch.delenv('JWT_SECRET_KEY', raising=False)
    with pytest.raises(RuntimeError):
        create_app('production')


def test_idor_bola_protections_across_resources(client):
    """Users cannot read or mutate bookings, payments, estimates, inspections, complaints, or AI items owned by others."""
    # Priya (user_id=2, customer_id=2) vs Vivek's booking BK-1001 (customer_id=1)
    priya_headers = {'X-User-Id': '2'}

    assert client.get('/api/bookings/BK-1001', headers=priya_headers).status_code == 403
    assert client.put('/api/bookings/BK-1001/status', json={'status': 'CANCELLED'}, headers=priya_headers).status_code == 403
    assert client.get('/api/estimates/BK-1001', headers=priya_headers).status_code == 403
    assert client.get('/api/inspections/BK-1001', headers=priya_headers).status_code == 403
    assert client.get('/api/payments/TXN-FC-984210', headers=priya_headers).status_code == 403
    assert client.get('/api/payments/booking/BK-1001', headers=priya_headers).status_code == 403

    # Booking owner customer cannot mark repair COMPLETED
    vivek_headers = {'X-User-Id': '1'}
    assert client.put('/api/bookings/BK-1001/status', json={'status': 'COMPLETED'}, headers=vivek_headers).status_code == 403

    # Non-assigned technician (Ravi user_id=4) cannot modify Imran's booking BK-1003
    ravi_headers = {'X-User-Id': '4'}
    assert client.put('/api/bookings/BK-1003/status', json={'status': 'ON_THE_WAY'}, headers=ravi_headers).status_code == 403

    # Customer cannot reserve inventory parts
    assert client.post('/api/inventory/reserve', json={'booking_id': 'BK-1001', 'part_id': 'PRT-RF-001'}, headers=vivek_headers).status_code == 403

    # Cross-customer complaint protection
    cmp_res = client.post('/api/complaints', json={
        'booking_id': 'BK-1001',
        'category': 'POOR_REPAIR',
        'description': 'Test complaint'
    }, headers=vivek_headers)
    assert cmp_res.status_code == 201
    cmp_id = cmp_res.get_json()['data']['id']
    assert client.get(f'/api/complaints/{cmp_id}', headers=priya_headers).status_code == 403
    assert client.post(f'/api/complaints/{cmp_id}/update', json={'message': 'Hijack'}, headers=priya_headers).status_code == 403

    # Non-admin customer cannot change complaint status
    assert client.post(
        f'/api/complaints/{cmp_id}/update',
        json={'message': 'Close it', 'status_change': 'RESOLVED'},
        headers=vivek_headers
    ).status_code == 403

    # Authenticated AI prediction feedback IDOR check
    diag_res = client.post('/api/ai/diagnose', json={'description': 'AC not cooling'}, headers=vivek_headers)
    pred_id = diag_res.get_json()['data'].get('prediction_id')
    if pred_id:
        assert client.post('/api/ai/feedback', json={'prediction_id': pred_id, 'is_accurate': False}, headers=priya_headers).status_code == 403


def test_dispute_and_warranty_profile_id_binding(client):
    """Disputes and warranty claims resolve profile IDs accurately and enforce ownership."""
    priya_headers = {'X-User-Id': '2'}
    # Priya cannot file dispute or warranty claim against Vivek's BK-1001
    assert client.post('/api/disputes', json={
        'booking_id': 'BK-1001',
        'title': 'Unauthorized dispute',
        'description': 'Should be forbidden'
    }, headers=priya_headers).status_code == 403

    assert client.post('/api/warranty/claims', json={
        'original_booking_id': 'BK-1001',
        'symptom': 'Repeat issue'
    }, headers=priya_headers).status_code == 403

    # User ID 2 (Priya) has Customer.id == 2; verify dispute stores Customer.id cleanly
    vivek_headers = {'X-User-Id': '1'}
    dsp_res = client.post('/api/disputes', json={
        'booking_id': 'BK-1001',
        'title': 'Compressor issue',
        'description': 'Noise returned'
    }, headers=vivek_headers)
    assert dsp_res.status_code == 201
    dsp_id = dsp_res.get_json()['data']['dispute_id']
    assert client.get(f'/api/disputes/{dsp_id}', headers=priya_headers).status_code == 403
    assert client.post(f'/api/disputes/{dsp_id}/messages', json={'message': 'Intrusion'}, headers=priya_headers).status_code == 403


def test_audit_service_isolated_from_workspace():
    """Tests must never write into workspace database/audit_logs/secure_audit_chain.jsonl."""
    assert AuditService._storage_path is not None
    norm_path = os.path.normpath(AuditService._storage_path).lower()
    assert os.path.join('database', 'audit_logs') not in norm_path


def test_health_endpoint_and_advanced_diagnostics_rbac(client):
    """Health check is public; diagnostics require tech/admin; escrow requires admin."""
    health = client.get('/api/health')
    assert health.status_code == 200
    assert health.get_json()['data']['status'] == 'ok'

    # Unauthenticated rejected
    assert client.post('/api/diagnostics/power-electronics/dc-bus', json={}).status_code == 401
    assert client.get('/api/diagnostics/escrow/trial-balance').status_code == 401

    # Customer rejected
    cust_headers = {'X-User-Id': '1'}
    assert client.post('/api/diagnostics/power-electronics/dc-bus', json={}, headers=cust_headers).status_code == 403
    assert client.get('/api/diagnostics/escrow/trial-balance', headers=cust_headers).status_code == 403

    # Technician allowed on technical diagnostics, forbidden on escrow ledger
    tech_headers = {'X-User-Id': '4'}
    assert client.post('/api/diagnostics/power-electronics/dc-bus', json={}, headers=tech_headers).status_code == 200
    assert client.get('/api/diagnostics/escrow/trial-balance', headers=tech_headers).status_code == 403

    # Admin allowed on escrow ledger
    admin_headers = {'X-User-Id': '8'}
    assert client.get('/api/diagnostics/escrow/trial-balance', headers=admin_headers).status_code == 200


def test_scheduler_and_i18n_jwt_authorization(client):
    """Scheduler reserve enforces booking ownership and i18n supports JWT Bearer auth."""
    # Priya (user 2) cannot reserve slot for Vivek's BK-1001
    res = client.post('/api/scheduler/reserve', json={
        'technician_id': 1,
        'date': '2026-12-20',
        'time_slot': 'MORNING',
        'booking_id': 'BK-1001',
    }, headers={'X-User-Id': '2'})
    assert res.status_code == 403

    # Login via JWT and set i18n preference without session cookie
    login_res = client.post('/api/auth/login', json={
        'email': 'vivek@fixconnect.local',
        'password': 'password123'
    })
    token = login_res.get_json()['data']['access_token']
    client.post('/api/auth/logout')

    pref_res = client.post(
        '/api/i18n/preference',
        json={'language_code': 'hi'},
        headers={'Authorization': f'Bearer {token}'}
    )
    assert pref_res.status_code == 200
    assert pref_res.get_json()['data']['language_code'] == 'hi'


def test_no_hardcoded_secrets_in_compose_or_auth_html():
    """Verify docker-compose and frontend auth HTML files contain no hardcoded secrets."""
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    compose_txt = open(os.path.join(project_root, 'docker-compose.yml'), encoding='utf-8').read()
    for leaked in ['fixconnect-super-secret-production-key-2026', 'fixconnect_secure_pwd_2026', 'root_secure_password_2026']:
        assert leaked not in compose_txt

    for fname in ['admin-login.html', 'technician-login.html', 'customer-login.html', 'customer-register.html']:
        html_txt = open(os.path.join(project_root, 'frontend', 'auth', fname), encoding='utf-8').read()
        for pwd in ['adminsecret2026', 'techpass123', 'secret123', 'password123']:
            assert pwd not in html_txt, f"Found hardcoded password '{pwd}' in {fname}"
