"""
FIXCONNECT - Multi-Party Escrow Settlements REST Blueprint (/api/escrow-settlements)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.escrow_settlements.service import EscrowSettlementService
from backend.domains.escrow_settlements.validators import EscrowSettlementError
from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success

escrow_settlements_bp = Blueprint(
    'escrow_settlements',
    __name__,
    url_prefix='/api/escrow-settlements',
)


def _handle_es_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except EscrowSettlementError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@escrow_settlements_bp.route('/overview', methods=['GET'])
@admin_required
@_handle_es_errors
def get_overview():
    return api_success(data=EscrowSettlementService.get_overview())


@escrow_settlements_bp.route('/instructions', methods=['POST'])
@admin_required
@_handle_es_errors
def create_instruction():
    payload = request.get_json(silent=True) or {}
    res = EscrowSettlementService.create_split_instruction(payload)
    return api_success(data=res, message=f"Split instruction {res['instruction_ref']} created", status_code=201)


@escrow_settlements_bp.route('/batches/run', methods=['POST'])
@admin_required
@_handle_es_errors
def run_batch():
    payload = request.get_json(silent=True) or {}
    res = EscrowSettlementService.run_settlement_batch(payload.get('settlement_cycle', 'T_PLUS_2'), g.current_user.id)
    return api_success(data=res, message=f"Settlement batch {res['batch_code']} disbursed", status_code=201)


@escrow_settlements_bp.route('/reserves/<int:reserve_id>/decision', methods=['POST'])
@admin_required
@_handle_es_errors
def decide_reserve(reserve_id):
    payload = request.get_json(silent=True) or {}
    res = EscrowSettlementService.release_holdback_reserve(reserve_id, payload.get('action', 'RELEASE'), payload.get('note', ''))
    return api_success(data=res, message="Holdback reserve updated")


@escrow_settlements_bp.route('/retries', methods=['POST'])
@admin_required
@_handle_es_errors
def queue_retry():
    payload = request.get_json(silent=True) or {}
    res = EscrowSettlementService.queue_payout_retry(payload.get('instruction_id'), payload.get('failure_reason', 'Bank timeout'))
    return api_success(data=res, message="Payout retry queued", status_code=201)


@escrow_settlements_bp.route('/retries/<int:retry_id>/advance', methods=['POST'])
@admin_required
@_handle_es_errors
def advance_retry(retry_id):
    payload = request.get_json(silent=True) or {}
    res = EscrowSettlementService.advance_payout_retry(retry_id, bool(payload.get('succeeded', True)))
    return api_success(data=res, message="Payout retry updated")
