"""
FIXCONNECT - Zone Expansion REST Blueprint (/api/zone-expansion)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.zone_expansion.service import ZoneExpansionService
from backend.domains.zone_expansion.validators import ZoneExpansionError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

zone_expansion_bp = Blueprint(
    'zone_expansion',
    __name__,
    url_prefix='/api/zone-expansion',
)


def _handle_zxp_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ZoneExpansionError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@zone_expansion_bp.route('/overview', methods=['GET'])
@login_required
@_handle_zxp_errors
def get_overview():
    return api_success(data=ZoneExpansionService.get_overview())


@zone_expansion_bp.route('/pincodes', methods=['POST'])
@admin_required
@_handle_zxp_errors
def register_pincode():
    payload = request.get_json(silent=True) or {}
    res = ZoneExpansionService.register_pincode(payload)
    return api_success(data=res, message=f"Pincode {res['pincode']} scored", status_code=201)


@zone_expansion_bp.route('/pincodes/<int:pincode_id>/budgets', methods=['POST'])
@admin_required
@_handle_zxp_errors
def approve_budget(pincode_id):
    payload = request.get_json(silent=True) or {}
    res = ZoneExpansionService.approve_budget(
        pincode_id=pincode_id,
        marketing_inr=float(payload.get('marketing_budget_inr', 50000.0)),
        hub_setup_inr=float(payload.get('hub_setup_inr', 100000.0)),
        payback_months=int(payload.get('projected_payback_months', 6)),
    )
    return api_success(data=res, message="Launch budget approved", status_code=201)


@zone_expansion_bp.route('/pincodes/<int:pincode_id>/go-live', methods=['POST'])
@admin_required
@_handle_zxp_errors
def evaluate_go_live(pincode_id):
    payload = request.get_json(silent=True) or {}
    res = ZoneExpansionService.evaluate_go_live(pincode_id, bool(payload.get('spares_hub_linked', False)))
    return api_success(data=res, message="Go-live readiness evaluated", status_code=201)
