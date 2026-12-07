"""
FIXCONNECT - Warehouse Transfers REST Blueprint (/api/warehouse-transfers)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.warehouse_transfers.service import WarehouseTransfersService
from backend.domains.warehouse_transfers.validators import WarehouseTransferError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

warehouse_transfers_bp = Blueprint(
    'warehouse_transfers',
    __name__,
    url_prefix='/api/warehouse-transfers',
)


def _handle_wht_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except WarehouseTransferError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@warehouse_transfers_bp.route('/overview', methods=['GET'])
@login_required
@_handle_wht_errors
def get_overview():
    return api_success(data=WarehouseTransfersService.get_overview())


@warehouse_transfers_bp.route('/balances', methods=['POST'])
@admin_required
@_handle_wht_errors
def set_balance():
    payload = request.get_json(silent=True) or {}
    res = WarehouseTransfersService.set_hub_balance(
        hub_code=payload.get('hub_code', ''),
        sku_code=payload.get('sku_code', ''),
        qty_on_hand=int(payload.get('qty_on_hand', 0)),
        reorder_floor=int(payload.get('reorder_floor', 5)),
    )
    return api_success(data=res, message="Hub stock balance synced", status_code=201)


@warehouse_transfers_bp.route('/dispatch', methods=['POST'])
@admin_required
@_handle_wht_errors
def dispatch_transfer():
    payload = request.get_json(silent=True) or {}
    res = WarehouseTransfersService.dispatch_transfer(
        payload=payload,
        courier_partner=payload.get('courier_partner', 'Internal Van'),
        vehicle_no=payload.get('vehicle_no', 'KA01FC990'),
    )
    return api_success(data=res, message="Inter-hub transfer dispatched", status_code=201)


@warehouse_transfers_bp.route('/transfers/<int:transfer_id>/receive', methods=['POST'])
@login_required
@_handle_wht_errors
def receive_transfer(transfer_id):
    payload = request.get_json(silent=True) or {}
    res = WarehouseTransfersService.receive_transfer(transfer_id, int(payload.get('qty_received', 0)))
    return api_success(data=res, message="Transfer receipt audited")
