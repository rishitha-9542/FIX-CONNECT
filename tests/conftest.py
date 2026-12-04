"""
FIXCONNECT - Test Configuration & Pytest Fixtures
Sets up in-memory test database and mock clients.
"""

import pytest
import os
import shutil
import sys
import tempfile

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.app import create_app
from backend.extensions import db
from backend.services.audit_service import AuditService
from database.init_db import seed_via_models


@pytest.fixture(autouse=True, scope='session')
def isolate_audit_and_uploads():
    """
    Isolates AuditService persistent storage and upload folders to a temporary
    directory for the duration of the pytest session so tests never mutate
    database/audit_logs/secure_audit_chain.jsonl or workspace runtime files.
    """
    tmp_root = tempfile.mkdtemp(prefix='fixconnect_test_runtime_')
    tmp_audit_dir = os.path.join(tmp_root, 'audit_logs')
    os.makedirs(tmp_audit_dir, exist_ok=True)

    orig_initialize = AuditService.initialize.__func__

    @classmethod
    def _isolated_initialize(cls, storage_dir=None):
        target_dir = storage_dir if storage_dir is not None else tmp_audit_dir
        return orig_initialize(cls, storage_dir=target_dir)

    AuditService.initialize = _isolated_initialize
    AuditService.initialize(storage_dir=tmp_audit_dir)

    yield tmp_root

    AuditService.initialize = classmethod(orig_initialize)
    AuditService._chain = []
    AuditService._last_hash = "GENESIS_BLOCK_0000000000000000"
    AuditService._storage_path = None
    shutil.rmtree(tmp_root, ignore_errors=True)


@pytest.fixture(scope='session')
def app():
    """Session-wide test Flask application."""
    test_app = create_app('testing')
    return test_app


@pytest.fixture(scope='function')
def client(app):
    """Test client with isolated database and cleared rate limits per test."""
    from backend.services.auth_service import AuthService
    AuthService.clear_rate_limits()
    with app.app_context():
        db.create_all()
        seed_via_models(app)
        yield app.test_client()
        db.session.remove()
        db.drop_all()
    AuthService.clear_rate_limits()


@pytest.fixture
def customer_headers():
    return {'X-User-Id': '1', 'X-User-Role': 'CUSTOMER'}


@pytest.fixture
def technician_headers():
    return {'X-User-Id': '4', 'X-User-Role': 'TECHNICIAN'}


@pytest.fixture
def admin_headers():
    return {'X-User-Id': '8', 'X-User-Role': 'ADMIN'}
