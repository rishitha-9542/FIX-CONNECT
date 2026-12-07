"""
FIXCONNECT - Escalation Desk REST Blueprint (/api/escalation-desk)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.escalation_desk.service import EscalationDeskService
from backend.domains.escalation_desk.validators import EscalationDeskError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

escalation_desk_bp = Blueprint(
    'escalation_desk',
    __name__,
    url_prefix='/api/escalation-desk',
)


def _handle_esc_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except EscalationDeskError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@escalation_desk_bp.route('/overview', methods=['GET'])
@login_required
@_handle_esc_errors
def get_overview():
    return api_success(data=EscalationDeskService.get_overview())


@escalation_desk_bp.route('/tickets', methods=['POST'])
@login_required
@_handle_esc_errors
def file_ticket():
    payload = request.get_json(silent=True) or {}
    res = EscalationDeskService.file_ticket(payload)
    return api_success(data=res, message=f"Grievance {res['ticket_ref']} filed", status_code=201)


@escalation_desk_bp.route('/tickets/<int:ticket_id>/goodwill', methods=['POST'])
@admin_required
@_handle_esc_errors
def grant_goodwill(ticket_id):
    payload = request.get_json(silent=True) or {}
    admin_id = int(getattr(g, 'user_id', None) or 8)
    res = EscalationDeskService.grant_goodwill(ticket_id, float(payload.get('amount_inr', 0.0)), admin_id)
    return api_success(data=res, message=f"Goodwill credit {res['voucher_ref']} issued", status_code=201)


@escalation_desk_bp.route('/tickets/<int:ticket_id>/notices', methods=['POST'])
@admin_required
@_handle_esc_errors
def attach_notice(ticket_id):
    payload = request.get_json(silent=True) or {}
    res = EscalationDeskService.attach_regulatory_notice(
        ticket_id,
        payload.get('authority_name', 'National Consumer Helpline'),
        payload.get('response_due_date', '2026-12-20'),
    )
    return api_success(data=res, message="Regulatory notice linked", status_code=201)


@escalation_desk_bp.route('/tickets/<int:ticket_id>/resolve', methods=['POST'])
@admin_required
@_handle_esc_errors
def resolve_ticket(ticket_id):
    payload = request.get_json(silent=True) or {}
    res = EscalationDeskService.resolve_with_rca(
        ticket_id,
        payload.get('category', 'BILLING_DISPUTE'),
        payload.get('corrective_action', ''),
    )
    return api_success(data=res, message="Grievance closed with RCA")
