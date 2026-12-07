"""
FIXCONNECT - Alert Routing REST Blueprint (/api/alert-routing)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.alert_routing.service import AlertRoutingService
from backend.domains.alert_routing.validators import AlertRoutingError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

alert_routing_bp = Blueprint(
    'alert_routing',
    __name__,
    url_prefix='/api/alert-routing',
)


def _handle_alr_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except AlertRoutingError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@alert_routing_bp.route('/overview', methods=['GET'])
@login_required
@_handle_alr_errors
def get_overview():
    return api_success(data=AlertRoutingService.get_overview())


@alert_routing_bp.route('/policies', methods=['POST'])
@admin_required
@_handle_alr_errors
def create_policy():
    payload = request.get_json(silent=True) or {}
    res = AlertRoutingService.create_policy(payload)
    return api_success(data=res, message=f"Policy {res['policy_code']} saved", status_code=201)


@alert_routing_bp.route('/shifts', methods=['POST'])
@admin_required
@_handle_alr_errors
def add_shift():
    payload = request.get_json(silent=True) or {}
    res = AlertRoutingService.add_oncall_shift(
        service_domain=payload.get('service_domain', ''),
        engineer_name=payload.get('engineer_name', ''),
        engineer_contact=payload.get('engineer_contact', ''),
        shift_date=payload.get('shift_date', '2026-12-07'),
    )
    return api_success(data=res, message="On-call shift scheduled", status_code=201)


@alert_routing_bp.route('/incidents', methods=['POST'])
@login_required
@_handle_alr_errors
def trigger_incident():
    payload = request.get_json(silent=True) or {}
    res = AlertRoutingService.trigger_incident(int(payload.get('policy_id', 0)), payload.get('summary', ''))
    return api_success(data=res, message="Incident triggered and on-call paged", status_code=201)


@alert_routing_bp.route('/incidents/<int:incident_id>/transition', methods=['POST'])
@login_required
@_handle_alr_errors
def transition_incident(incident_id):
    payload = request.get_json(silent=True) or {}
    res = AlertRoutingService.transition_incident(incident_id, payload.get('status', 'ACKNOWLEDGED'))
    return api_success(data=res, message="Incident transitioned")
