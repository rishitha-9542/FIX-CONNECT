"""
FIXCONNECT - Test Configuration & Pytest Fixtures
Sets up in-memory test database and mock clients.
"""

import pytest
import os
import sys

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.app import create_app
from backend.extensions import db
from database.init_db import seed_via_models


@pytest.fixture(scope='session')
def app():
    """Session-wide test Flask application."""
    test_app = create_app('testing')
    return test_app


@pytest.fixture(scope='function')
def client(app):
    """Test client with isolated database per test."""
    with app.app_context():
        db.create_all()
        seed_via_models(app)
        yield app.test_client()
        db.session.remove()
        db.drop_all()


@pytest.fixture
def customer_headers():
    return {'X-User-Id': '1', 'X-User-Role': 'CUSTOMER'}


@pytest.fixture
def technician_headers():
    return {'X-User-Id': '4', 'X-User-Role': 'TECHNICIAN'}


@pytest.fixture
def admin_headers():
    return {'X-User-Id': '8', 'X-User-Role': 'ADMIN'}
