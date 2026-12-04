"""
FIXCONNECT - Procurement RFQ & Rate Contract REST Blueprint (/api/procurement-rfq)
"""

from decimal import Decimal
from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success
from backend.domains.procurement_rfq.service import ProcurementRFQService
from backend.domains.procurement_rfq.validators import ProcurementRFQError

procurement_rfq_bp = Blueprint('procurement_rfq', __name__, url_prefix='/api/procurement-rfq')


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ProcurementRFQError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@procurement_rfq_bp.route('/rfqs', methods=['POST'])
@admin_required
@_handle_errors
def create_rfq():
    rfq = ProcurementRFQService.create_rfq(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=rfq, message=f"RFQ {rfq['rfq_number']} published", status_code=201)


@procurement_rfq_bp.route('/rfqs', methods=['GET'])
@admin_required
@_handle_errors
def list_rfqs():
    rows = ProcurementRFQService.list_rfqs(status=request.args.get('status'))
    return api_success(data={'rfqs': rows, 'count': len(rows)})


@procurement_rfq_bp.route('/rfqs/<int:rfq_id>/bids', methods=['POST'])
@admin_required
@_handle_errors
def submit_bid(rfq_id: int):
    bid = ProcurementRFQService.submit_bid(rfq_id, request.get_json(silent=True) or {})
    return api_success(data=bid, message=f"Bid {bid['bid_ref']} recorded", status_code=201)


@procurement_rfq_bp.route('/rfqs/<int:rfq_id>/evaluate', methods=['GET'])
@admin_required
@_handle_errors
def evaluate_rfq(rfq_id: int):
    res = ProcurementRFQService.evaluate_rfq(rfq_id)
    return api_success(data=res)


@procurement_rfq_bp.route('/rfqs/<int:rfq_id>/award', methods=['POST'])
@admin_required
@_handle_errors
def award_rfq(rfq_id: int):
    res = ProcurementRFQService.award_bid(
        rfq_id,
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=res, message=f"Award {res['award']['award_ref']} issued", status_code=201)


@procurement_rfq_bp.route('/rate-contracts', methods=['GET'])
@admin_required
@_handle_errors
def list_contracts():
    rows = ProcurementRFQService.list_rate_contracts(sku=request.args.get('sku'))
    return api_success(data={'rate_contracts': rows, 'count': len(rows)})


@procurement_rfq_bp.route('/rate-contracts/check-spot', methods=['POST'])
@admin_required
@_handle_errors
def check_spot():
    payload = request.get_json(silent=True) or {}
    sku = str(payload.get('sku') or '').strip()
    if not sku:
        return api_error("sku is required", status_code=400)
    price = Decimal(str(payload.get('spot_unit_price') or '0'))
    res = ProcurementRFQService.check_spot_quote_against_contract(sku, price)
    return api_success(data=res)
