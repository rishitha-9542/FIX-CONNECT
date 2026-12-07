"""
FIXCONNECT - Spare Demand Spikes REST Blueprint (/api/demand-spikes)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.spare_demand_spikes.service import SpareDemandSpikeService
from backend.domains.spare_demand_spikes.validators import DemandSpikeError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

spare_demand_spikes_bp = Blueprint(
    'spare_demand_spikes',
    __name__,
    url_prefix='/api/demand-spikes',
)


def _handle_sds_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except DemandSpikeError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@spare_demand_spikes_bp.route('/overview', methods=['GET'])
@login_required
@_handle_sds_errors
def get_overview():
    return api_success(data=SpareDemandSpikeService.get_overview())


@spare_demand_spikes_bp.route('/signals', methods=['POST'])
@admin_required
@_handle_sds_errors
def publish_signal():
    payload = request.get_json(silent=True) or {}
    res = SpareDemandSpikeService.publish_signal(
        city_code=payload.get('city_code', ''),
        condition_type=payload.get('condition_type', 'HEATWAVE'),
        severity_multiplier=float(payload.get('severity_multiplier', 1.5)),
    )
    return api_success(data=res, message=f"Spike signal {res['signal_ref']} active", status_code=201)


@spare_demand_spikes_bp.route('/overrides', methods=['POST'])
@admin_required
@_handle_sds_errors
def apply_override():
    payload = request.get_json(silent=True) or {}
    res = SpareDemandSpikeService.apply_buffer_override(
        signal_id=int(payload.get('signal_id', 0)),
        sku_code=payload.get('sku_code', ''),
        base_buffer_qty=int(payload.get('base_buffer_qty', 0)),
        current_stock_qty=int(payload.get('current_stock_qty', 0)),
        unit_cost_inr=float(payload.get('unit_cost_inr', 500.0)),
    )
    return api_success(data=res, message="Buffer override applied", status_code=201)
