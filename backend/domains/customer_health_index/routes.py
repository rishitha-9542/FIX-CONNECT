"""
FIXCONNECT - Customer Health Index REST Blueprint (/api/customer-health)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.customer_health_index.service import CustomerHealthService
from backend.domains.customer_health_index.validators import CustomerHealthError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

customer_health_index_bp = Blueprint(
    'customer_health_index',
    __name__,
    url_prefix='/api/customer-health',
)


def _handle_chi_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except CustomerHealthError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@customer_health_index_bp.route('/overview', methods=['GET'])
@login_required
@_handle_chi_errors
def get_overview():
    return api_success(data=CustomerHealthService.get_overview())


@customer_health_index_bp.route('/evaluate', methods=['POST'])
@admin_required
@_handle_chi_errors
def evaluate_customer():
    payload = request.get_json(silent=True) or {}
    res = CustomerHealthService.evaluate_customer(
        customer_id=int(payload.get('customer_id', 0)),
        cancellations_90d=int(payload.get('cancellations_90d', 0)),
        nps_rating=int(payload.get('nps_rating', 8)),
        delayed_visits=int(payload.get('delayed_visits', 0)),
    )
    return api_success(data=res, message='Customer health evaluated', status_code=201)


@customer_health_index_bp.route('/offers/<int:offer_id>/outcome', methods=['POST'])
@login_required
@_handle_chi_errors
def record_outcome(offer_id):
    payload = request.get_json(silent=True) or {}
    res = CustomerHealthService.record_outcome(
        offer_id=offer_id,
        retained=bool(payload.get('retained', True)),
        follow_up_booking_ref=payload.get('follow_up_booking_ref', ''),
    )
    return api_success(data=res, message='Retention outcome logged', status_code=201)
