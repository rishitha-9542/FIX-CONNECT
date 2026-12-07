"""
FIXCONNECT - Spare Returns REST Blueprint (/api/spare-returns)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.spare_returns.service import SpareReturnsService
from backend.domains.spare_returns.validators import SpareReturnsError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

spare_returns_bp = Blueprint(
    'spare_returns',
    __name__,
    url_prefix='/api/spare-returns',
)


def _handle_spr_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SpareReturnsError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@spare_returns_bp.route('/overview', methods=['GET'])
@login_required
@_handle_spr_errors
def get_overview():
    return api_success(data=SpareReturnsService.get_overview())


@spare_returns_bp.route('/rmas', methods=['POST'])
@login_required
@_handle_spr_errors
def create_rma():
    payload = request.get_json(silent=True) or {}
    res = SpareReturnsService.create_rma(payload)
    return api_success(data=res, message=f"RMA {res['rma_ref']} initiated", status_code=201)


@spare_returns_bp.route('/rmas/<int:rma_id>/inspect', methods=['POST'])
@admin_required
@_handle_spr_errors
def inspect_rma(rma_id):
    payload = request.get_json(silent=True) or {}
    inspector_id = int(getattr(g, 'user_id', None) or 8)
    res = SpareReturnsService.inspect_and_credit_rma(
        rma_id=rma_id,
        condition_grade=payload.get('condition_grade', 'A_SEALED'),
        inspector_id=inspector_id,
        vendor_name=payload.get('vendor_name', 'Default Supplier'),
    )
    return api_success(data=res, message="RMA inspected and credit memo issued", status_code=201)
