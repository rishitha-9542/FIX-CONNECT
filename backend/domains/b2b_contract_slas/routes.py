"""
FIXCONNECT - B2B Contract SLAs REST Blueprint (/api/b2b-slas)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.b2b_contract_slas.service import B2bContractSlaService
from backend.domains.b2b_contract_slas.validators import B2bSlaError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

b2b_contract_slas_bp = Blueprint(
    'b2b_contract_slas',
    __name__,
    url_prefix='/api/b2b-slas',
)


def _handle_bcs_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except B2bSlaError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@b2b_contract_slas_bp.route('/overview', methods=['GET'])
@login_required
@_handle_bcs_errors
def get_overview():
    return api_success(data=B2bContractSlaService.get_overview())


@b2b_contract_slas_bp.route('/policies', methods=['POST'])
@admin_required
@_handle_bcs_errors
def create_policy():
    payload = request.get_json(silent=True) or {}
    res = B2bContractSlaService.create_policy(payload)
    return api_success(data=res, message=f"B2B SLA {res['policy_code']} activated", status_code=201)


@b2b_contract_slas_bp.route('/policies/<int:policy_id>/breaches', methods=['POST'])
@login_required
@_handle_bcs_errors
def log_breach(policy_id):
    payload = request.get_json(silent=True) or {}
    res = B2bContractSlaService.log_breach_incident(
        policy_id=policy_id,
        booking_id=int(payload.get('booking_id', 1)),
        delay_minutes=int(payload.get('delay_minutes', 15)),
        root_cause=payload.get('root_cause', 'Technician delay'),
    )
    return api_success(data=res, message="SLA breach logged", status_code=201)


@b2b_contract_slas_bp.route('/policies/<int:policy_id>/evaluate', methods=['POST'])
@admin_required
@_handle_bcs_errors
def evaluate_month(policy_id):
    payload = request.get_json(silent=True) or {}
    res = B2bContractSlaService.evaluate_month(
        policy_id=policy_id,
        month_tag=payload.get('month_tag', '2026-12'),
        total_tickets=int(payload.get('total_tickets', 50)),
        breached_tickets=int(payload.get('breached_tickets', 0)),
    )
    return api_success(data=res, message="Monthly SLA scorecard computed", status_code=201)
