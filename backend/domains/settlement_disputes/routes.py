"""
FIXCONNECT - Settlement Disputes REST Blueprint (/api/settlement-disputes)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.settlement_disputes.service import SettlementDisputesService
from backend.domains.settlement_disputes.validators import SettlementDisputeError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

settlement_disputes_bp = Blueprint(
    'settlement_disputes',
    __name__,
    url_prefix='/api/settlement-disputes',
)


def _handle_sdp_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SettlementDisputeError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@settlement_disputes_bp.route('/overview', methods=['GET'])
@login_required
@_handle_sdp_errors
def get_overview():
    return api_success(data=SettlementDisputesService.get_overview())


@settlement_disputes_bp.route('/tickets', methods=['POST'])
@login_required
@_handle_sdp_errors
def open_dispute():
    payload = request.get_json(silent=True) or {}
    res = SettlementDisputesService.open_dispute(payload)
    return api_success(data=res, message=f"Dispute {res['ticket_ref']} opened", status_code=201)


@settlement_disputes_bp.route('/tickets/<int:ticket_id>/evidence', methods=['POST'])
@login_required
@_handle_sdp_errors
def attach_evidence(ticket_id):
    payload = request.get_json(silent=True) or {}
    res = SettlementDisputesService.attach_evidence(
        ticket_id=ticket_id,
        evidence_type=payload.get('evidence_type', 'RECEIPT'),
        notes=payload.get('notes', ''),
    )
    return api_success(data=res, message="Evidence attached", status_code=201)


@settlement_disputes_bp.route('/tickets/<int:ticket_id>/adjudicate', methods=['POST'])
@admin_required
@_handle_sdp_errors
def adjudicate(ticket_id):
    payload = request.get_json(silent=True) or {}
    admin_id = int(getattr(g, 'user_id', None) or 8)
    res = SettlementDisputesService.adjudicate(
        ticket_id=ticket_id,
        approve=bool(payload.get('approve', True)),
        approved_amount_inr=float(payload.get('approved_amount_inr', 0.0)),
        admin_id=admin_id,
        decision_note=payload.get('decision_note', ''),
    )
    return api_success(data=res, message="Settlement dispute adjudicated")
