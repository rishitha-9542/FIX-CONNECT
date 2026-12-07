"""
FIXCONNECT - Dynamic Pricing Rules REST Blueprint (/api/pricing-rules)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.dynamic_pricing_rules.service import DynamicPricingService
from backend.domains.dynamic_pricing_rules.validators import PricingRuleError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

dynamic_pricing_rules_bp = Blueprint(
    'dynamic_pricing_rules',
    __name__,
    url_prefix='/api/pricing-rules',
)


def _handle_dpr_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except PricingRuleError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@dynamic_pricing_rules_bp.route('/overview', methods=['GET'])
@login_required
@_handle_dpr_errors
def get_overview():
    return api_success(data=DynamicPricingService.get_overview())


@dynamic_pricing_rules_bp.route('/rules', methods=['POST'])
@admin_required
@_handle_dpr_errors
def create_rule():
    payload = request.get_json(silent=True) or {}
    res = DynamicPricingService.create_rule(payload)
    return api_success(data=res, message=f"Pricing rule {res['rule_code']} created", status_code=201)


@dynamic_pricing_rules_bp.route('/vouchers', methods=['POST'])
@admin_required
@_handle_dpr_errors
def create_voucher():
    payload = request.get_json(silent=True) or {}
    res = DynamicPricingService.create_voucher(payload)
    return api_success(data=res, message=f"Voucher {res['voucher_code']} created", status_code=201)


@dynamic_pricing_rules_bp.route('/overrides', methods=['POST'])
@admin_required
@_handle_dpr_errors
def set_surge_override():
    payload = request.get_json(silent=True) or {}
    admin_id = getattr(g, 'user_id', None) or 8
    res = DynamicPricingService.set_surge_override(
        zone_code=payload.get('zone_code', ''),
        capped_multiplier=float(payload.get('capped_multiplier', 1.15)),
        reason=payload.get('reason', ''),
        admin_id=int(admin_id),
    )
    return api_success(data=res, message="Zone surge cap activated", status_code=201)


@dynamic_pricing_rules_bp.route('/simulate', methods=['POST'])
@login_required
@_handle_dpr_errors
def simulate_quote():
    payload = request.get_json(silent=True) or {}
    res = DynamicPricingService.simulate_quote(payload)
    return api_success(data=res, message="Quote simulation computed", status_code=201)
