"""
FIXCONNECT - Cash Collection REST Blueprint (/api/cash-collection)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.cash_collection.service import CashCollectionService
from backend.domains.cash_collection.validators import CashCollectionError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

cash_collection_bp = Blueprint(
    'cash_collection',
    __name__,
    url_prefix='/api/cash-collection',
)


def _handle_cod_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except CashCollectionError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@cash_collection_bp.route('/overview', methods=['GET'])
@login_required
@_handle_cod_errors
def get_overview():
    return api_success(data=CashCollectionService.get_overview())


@cash_collection_bp.route('/float-limit', methods=['POST'])
@admin_required
@_handle_cod_errors
def set_float_limit():
    payload = request.get_json(silent=True) or {}
    res = CashCollectionService.configure_float_limit(
        technician_id=int(payload.get('technician_id', 0)),
        max_cash_hold_inr=float(payload.get('max_cash_hold_inr', 5000.0)),
    )
    return api_success(data=res, message="Technician cash float limit saved", status_code=201)


@cash_collection_bp.route('/collect', methods=['POST'])
@login_required
@_handle_cod_errors
def record_collection():
    payload = request.get_json(silent=True) or {}
    res = CashCollectionService.record_cod_collection(payload)
    return api_success(data=res, message="COD cash receipt recorded", status_code=201)


@cash_collection_bp.route('/deposit', methods=['POST'])
@login_required
@_handle_cod_errors
def submit_deposit():
    payload = request.get_json(silent=True) or {}
    res = CashCollectionService.submit_deposit(
        technician_id=int(payload.get('technician_id', 0)),
        deposited_inr=float(payload.get('deposited_inr', 0.0)),
        channel=payload.get('deposit_channel', 'UPI_QR'),
    )
    return api_success(data=res, message="Deposit batch reconciled", status_code=201)
