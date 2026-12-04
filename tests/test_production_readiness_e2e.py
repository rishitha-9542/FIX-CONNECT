"""
End-to-end security, health probes, rate limiting, DB performance index,
and container deployment configuration tests.
"""

import os
import pytest
import sqlalchemy as sa
from backend.extensions import db
from backend.middleware.request_guard import api_rate_limiter
from backend.utils.db_indexes import ensure_performance_indexes, RECOMMENDED_INDEXES
from backend.config import ProductionConfig


def test_health_live_and_ready_probes_with_security_headers(client):
    r_health = client.get('/api/health', headers={'X-Request-ID': 'req-trace-001'})
    assert r_health.status_code == 200
    assert r_health.headers.get('X-Request-ID') == 'req-trace-001'
    assert r_health.headers.get('X-Response-Time-Ms') is not None
    assert 'no-store' in (r_health.headers.get('Cache-Control') or '')
    assert r_health.headers.get('Content-Security-Policy') is not None

    r_live = client.get('/api/health/live')
    assert r_live.status_code == 200
    live_data = r_live.get_json()['data']
    assert live_data['status'] == 'alive'
    assert live_data['uptime_seconds'] >= 0.0

    r_ready = client.get('/api/health/ready')
    assert r_ready.status_code == 200
    assert r_ready.get_json()['data']['database'] == 'connected'


def test_unsafe_request_id_is_regenerated(client):
    res = client.get('/api/health', headers={'X-Request-ID': '<script>bad</script>'})
    assert res.status_code == 200
    assert res.headers.get('X-Request-ID') != '<script>bad</script>'
    assert len(res.headers.get('X-Request-ID')) >= 16


def test_sliding_window_rate_limiter_enforces_429(client, monkeypatch):
    api_rate_limiter.reset()
    monkeypatch.setenv('ENABLE_RATE_LIMIT_IN_TESTS', '1')
    monkeypatch.setenv('TEST_RATE_LIMIT_MAX', '3')

    for _ in range(3):
        r_ok = client.get('/api/locations/service-areas')
        assert r_ok.status_code == 200

    r_blocked = client.get('/api/locations/service-areas')
    assert r_blocked.status_code == 429
    assert r_blocked.headers.get('Retry-After') is not None
    assert r_blocked.headers.get('X-RateLimit-Remaining') == '0'
    api_rate_limiter.reset()


def test_performance_indexes_idempotent_creation(app, client):
    with app.app_context():
        first = ensure_performance_indexes(db.session)
        second = ensure_performance_indexes(db.session)
        inspector = sa.inspect(db.engine)

        # Idempotent second run should create zero duplicate indexes
        assert second['created'] == []
        for table_name, index_name, _ in RECOMMENDED_INDEXES:
            existing = {idx['name'] for idx in inspector.get_indexes(table_name)}
            assert index_name in existing
        assert isinstance(first['created'], list)


def test_production_deployment_files_and_config_validation(monkeypatch):
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    with open(os.path.join(root, 'Dockerfile'), 'r', encoding='utf-8') as f:
        dockerfile_text = f.read()
    with open(os.path.join(root, 'docker-compose.yml'), 'r', encoding='utf-8') as f:
        compose_text = f.read()
    with open(os.path.join(root, 'gunicorn.conf.py'), 'r', encoding='utf-8') as f:
        gunicorn_text = f.read()

    assert 'USER fixconnect' in dockerfile_text
    assert 'gunicorn' in dockerfile_text
    assert '/api/health/ready' in dockerfile_text
    assert '${SECRET_KEY:?' in compose_text
    assert 'fixconnect-super-secret-production-key-2026' not in compose_text
    assert 'workers =' in gunicorn_text

    monkeypatch.setenv('SECRET_KEY', 'short')
    with pytest.raises(RuntimeError):
        ProductionConfig.validate_production_settings()
