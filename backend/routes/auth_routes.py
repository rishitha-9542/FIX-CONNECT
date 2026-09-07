"""
FIXCONNECT - Authentication Routes (/api/auth)
Handles registration, login, logout, current user session check, and password reset.
"""

from flask import Blueprint, request, session, g
from backend.services.auth_service import AuthService
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/register/customer', methods=['POST'])
def register_customer():
    data = request.get_json() or {}
    success, result = AuthService.register_customer(data)
    if not success:
        return api_error(message=result, status_code=400)

    # Set session
    session['user_id'] = result['user']['id']
    session['user_role'] = result['user']['role']
    return api_success(data=result, message="Customer registration successful", status_code=201)


@auth_bp.route('/register/technician', methods=['POST'])
def register_technician():
    data = request.get_json() or {}
    success, result = AuthService.register_technician(data)
    if not success:
        return api_error(message=result, status_code=400)

    session['user_id'] = result['user']['id']
    session['user_role'] = result['user']['role']
    return api_success(data=result, message="Technician registration successful", status_code=201)


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    email = data.get('email', '')
    password = data.get('password', '')
    expected_role = data.get('role')

    success, result = AuthService.authenticate_user(email, password, expected_role)
    if not success:
        return api_error(message=result, status_code=401)

    # Store in session
    session['user_id'] = result['user']['id']
    session['user_role'] = result['user']['role']
    return api_success(data=result, message=f"Logged in as {result['user']['role']}")


@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return api_success(message="Logged out successfully")


@auth_bp.route('/me', methods=['GET'])
@login_required
def get_current_user_profile():
    user = g.current_user
    profile = None
    if user.role == 'CUSTOMER' and user.customer_profile:
        profile = user.customer_profile.to_dict()
    elif user.role == 'TECHNICIAN' and user.technician_profile:
        profile = user.technician_profile.to_dict()
    elif user.role == 'ADMIN' and user.admin_profile:
        profile = user.admin_profile.to_dict()

    return api_success(data={
        'user': user.to_dict(),
        'profile': profile
    })


@auth_bp.route('/change-password', methods=['POST'])
@login_required
def change_password():
    data = request.get_json() or {}
    old_pwd = data.get('old_password', '')
    new_pwd = data.get('new_password', '')
    success, msg = AuthService.change_password(g.current_user.id, old_pwd, new_pwd)
    if not success:
        return api_error(message=msg, status_code=400)
    return api_success(message=msg)
