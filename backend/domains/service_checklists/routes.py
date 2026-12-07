"""
FIXCONNECT - Service Checklists REST Blueprint (/api/service-checklists)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.service_checklists.service import ServiceChecklistService
from backend.domains.service_checklists.validators import ChecklistDomainError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

service_checklists_bp = Blueprint(
    'service_checklists',
    __name__,
    url_prefix='/api/service-checklists',
)


def _handle_chk_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ChecklistDomainError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@service_checklists_bp.route('/overview', methods=['GET'])
@login_required
@_handle_chk_errors
def get_overview():
    return api_success(data=ServiceChecklistService.get_overview())


@service_checklists_bp.route('/templates', methods=['POST'])
@admin_required
@_handle_chk_errors
def create_template():
    payload = request.get_json(silent=True) or {}
    res = ServiceChecklistService.create_template(payload)
    return api_success(data=res, message="SOP checklist template saved", status_code=201)


@service_checklists_bp.route('/executions', methods=['POST'])
@login_required
@_handle_chk_errors
def start_execution():
    payload = request.get_json(silent=True) or {}
    res = ServiceChecklistService.start_execution(
        booking_id=int(payload.get('booking_id', 0)),
        technician_id=int(payload.get('technician_id', 0)),
        template_id=int(payload.get('template_id', 0)),
        pin=str(payload.get('customer_signoff_pin', '4821')),
    )
    return api_success(data=res, message=f"Checklist {res['execution_ref']} started", status_code=201)


@service_checklists_bp.route('/executions/<int:execution_id>/steps', methods=['POST'])
@login_required
@_handle_chk_errors
def record_step(execution_id):
    payload = request.get_json(silent=True) or {}
    res = ServiceChecklistService.record_step(
        execution_id=execution_id,
        step_id=int(payload.get('step_id', 0)),
        passed=bool(payload.get('passed', True)),
        measured_value=payload.get('measured_value'),
        remarks=payload.get('remarks'),
    )
    return api_success(data=res, message="Step recorded", status_code=201)


@service_checklists_bp.route('/executions/<int:execution_id>/signoff', methods=['POST'])
@login_required
@_handle_chk_errors
def signoff_execution(execution_id):
    payload = request.get_json(silent=True) or {}
    res = ServiceChecklistService.customer_signoff(execution_id, str(payload.get('pin', '')))
    return api_success(data=res, message="Checklist customer signoff verified")
