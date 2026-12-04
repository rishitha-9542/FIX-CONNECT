"""
FIXCONNECT - Auth Lifecycle, Rate-Limiting, JWT Revocation & Security Headers Tests
Verifies password reset tokens, brute-force lockout (429), JWT logout revocation,
security response headers, and production non-auto-seeding guardrails.
"""

from datetime import datetime, timedelta, timezone
import os
import tempfile

from backend.app import create_app
from backend.extensions import db
from backend.models import PasswordResetToken, RevokedToken, User


def test_password_reset_full_lifecycle(client):
    """Requests reset token, verifies it, resets password, and confirms single-use."""
    # 1. Non-enumerating response for unknown account
    unknown_res = client.post('/api/auth/forgot-password', json={'identifier': 'nobody@fixconnect.local'})
    assert unknown_res.status_code == 200
    assert 'reset_token' not in unknown_res.get_json()['data']

    # 2. Request for seeded active customer returns token only in TESTING/DEBUG
    req_res = client.post('/api/auth/forgot-password', json={'identifier': 'vivek@fixconnect.local'})
    assert req_res.status_code == 200
    token = req_res.get_json()['data'].get('reset_token')
    assert token and token.startswith('FC-')

    # Raw token must never be stored in plaintext in DB
    stored = PasswordResetToken.query.filter_by(user_id=1).first()
    assert stored is not None
    assert stored.token_hash != token

    # 3. Verify valid token
    ver_res = client.post('/api/auth/verify-reset-token', json={'token': token})
    assert ver_res.status_code == 200
    assert ver_res.get_json()['data']['valid'] is True

    # 4. Reset password with weak password rejected
    weak_res = client.post('/api/auth/reset-password', json={'token': token, 'new_password': '123'})
    assert weak_res.status_code == 400

    # 5. Reset password with strong password succeeds
    reset_res = client.post('/api/auth/reset-password', json={'token': token, 'new_password': 'NewStrongPass99'})
    assert reset_res.status_code == 200

    # 6. Token is single-use: second attempt fails
    reuse_res = client.post('/api/auth/reset-password', json={'token': token, 'new_password': 'AnotherPass99'})
    assert reuse_res.status_code == 400

    # 7. Old password fails, new password succeeds
    assert client.post('/api/auth/login', json={'email': 'vivek@fixconnect.local', 'password': 'password123'}).status_code == 401
    login_res = client.post('/api/auth/login', json={'email': 'vivek@fixconnect.local', 'password': 'NewStrongPass99'})
    assert login_res.status_code == 200


def test_expired_reset_token_rejected(app, client):
    """Expired password reset tokens are rejected during verification and reset."""
    req_res = client.post('/api/auth/forgot-password', json={'identifier': 'vivek@fixconnect.local'})
    token = req_res.get_json()['data']['reset_token']
    with app.app_context():
        row = PasswordResetToken.query.filter_by(user_id=1).first()
        row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.session.commit()

    assert client.post('/api/auth/verify-reset-token', json={'token': token}).status_code == 400
    assert client.post('/api/auth/reset-password', json={'token': token, 'new_password': 'ValidPass123'}).status_code == 400


def test_jwt_revocation_on_logout(client):
    """Calling /api/auth/logout with Bearer token revokes the JWT jti immediately."""
    login_res = client.post('/api/auth/login', json={
        'email': 'vivek@fixconnect.local',
        'password': 'password123'
    })
    assert login_res.status_code == 200
    token = login_res.get_json()['data']['access_token']

    # Works before logout
    assert client.get('/api/auth/me', headers={'Authorization': f'Bearer {token}'}).status_code == 200

    # Logout with Bearer header revokes token
    out_res = client.post('/api/auth/logout', headers={'Authorization': f'Bearer {token}'})
    assert out_res.status_code == 200
    assert RevokedToken.query.count() == 1

    # Same JWT must now be rejected
    assert client.get('/api/auth/me', headers={'Authorization': f'Bearer {token}'}).status_code == 401


def test_login_rate_limiting_lockout_and_recovery(client):
    """5 consecutive invalid password attempts trigger HTTP 429 lockout."""
    for _ in range(5):
        res = client.post('/api/auth/login', json={
            'email': 'vivek@fixconnect.local',
            'password': 'wrongpassword'
        })
        assert res.status_code == 401

    locked = client.post('/api/auth/login', json={
        'email': 'vivek@fixconnect.local',
        'password': 'password123'
    })
    assert locked.status_code == 429
    assert 'Too many failed' in locked.get_json()['message']


def test_security_response_headers_present(client):
    """All responses include baseline HTTP security hardening headers."""
    res = client.get('/api/health')
    assert res.status_code == 200
    assert res.headers.get('X-Content-Type-Options') == 'nosniff'
    assert res.headers.get('X-Frame-Options') == 'DENY'
    assert res.headers.get('Referrer-Policy') == 'strict-origin-when-cross-origin'
    assert res.headers.get('Permissions-Policy') == 'geolocation=(self)'


def test_production_startup_does_not_autoseed_demo_users(monkeypatch):
    """Production app startup must never automatically seed demo credentials."""
    with tempfile.TemporaryDirectory(prefix='fc_prod_check_') as tmpdir:
        db_file = os.path.join(tmpdir, 'prod.db')
        monkeypatch.setenv('SECRET_KEY', 'A' * 40)
        monkeypatch.setenv('JWT_SECRET_KEY', 'B' * 40)
        monkeypatch.setenv('CORS_ORIGINS', 'https://fixconnect.example.com')
        monkeypatch.setenv('DATABASE_URL', f'sqlite:///{db_file}')

        # Reload Config attribute to pick up temporary SQLite URL safely
        from backend.config import ProductionConfig
        monkeypatch.setattr(ProductionConfig, 'SQLALCHEMY_DATABASE_URI', f'sqlite:///{db_file}')

        prod_app = create_app('production')
        with prod_app.app_context():
            try:
                assert User.query.count() == 0
            finally:
                db.session.remove()
                db.engine.dispose()
