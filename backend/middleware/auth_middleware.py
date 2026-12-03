"""
FIXCONNECT - Authentication & RBAC Middleware
Supports session-based cookies and JWT authorization tokens.
Protects routes per role: CUSTOMER, TECHNICIAN, ADMIN.
"""

from functools import wraps
from flask import request, session, g, current_app
from backend.extensions import db
from backend.models import User
from backend.services.auth_service import AuthService
from backend.utils.response import api_error


def get_current_user():
    """
    Resolves the current authenticated user from:
    1. Flask session cookie
    2. Signed JWT Bearer token in Authorization header
    3. X-User-Id header ONLY when TESTING and ALLOW_TEST_HEADER_AUTH are both True
    """
    user_id = session.get('user_id')

    if not user_id:
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header[7:].strip()
            claims = AuthService.verify_access_token(token)
            if claims and claims.get('sub'):
                try:
                    user_id = int(claims['sub'])
                except (TypeError, ValueError):
                    user_id = None

    if not user_id and current_app.config.get('TESTING') is True and current_app.config.get('ALLOW_TEST_HEADER_AUTH') is True:
        test_user_id = request.headers.get('X-User-Id')
        if test_user_id:
            try:
                user_id = int(test_user_id)
            except ValueError:
                pass

    if user_id:
        user = db.session.get(User, user_id)
        if user and user.status == 'ACTIVE':
            return user
    return None


def login_required(f):
    """Ensures a user is authenticated."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user:
            return api_error("Authentication required. Please log in.", status_code=401)
        g.current_user = user
        return f(*args, **kwargs)
    return decorated_function


def roles_required(*allowed_roles):
    """
    Enforces Role-Based Access Control (RBAC).
    Customer cannot access technician or admin routes.
    Technician cannot access admin routes.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user = get_current_user()
            if not user:
                return api_error("Authentication required. Please log in.", status_code=401)

            if user.role not in allowed_roles:
                return api_error(
                    f"Access forbidden: User role '{user.role}' is not authorized for this resource.",
                    status_code=403
                )
            g.current_user = user
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def customer_required(f):
    return roles_required('CUSTOMER')(f)


def technician_required(f):
    return roles_required('TECHNICIAN')(f)


def admin_required(f):
    return roles_required('ADMIN')(f)
