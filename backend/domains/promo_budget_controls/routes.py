"""
FIXCONNECT - Promo Budget Controls REST Blueprint (/api/promo-budgets)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.promo_budget_controls.service import PromoBudgetService
from backend.domains.promo_budget_controls.validators import PromoBudgetError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

promo_budget_controls_bp = Blueprint(
    'promo_budget_controls',
    __name__,
    url_prefix='/api/promo-budgets',
)


def _handle_pbc_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except PromoBudgetError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@promo_budget_controls_bp.route('/overview', methods=['GET'])
@login_required
@_handle_pbc_errors
def get_overview():
    return api_success(data=PromoBudgetService.get_overview())


@promo_budget_controls_bp.route('/campaigns', methods=['POST'])
@admin_required
@_handle_pbc_errors
def create_campaign():
    payload = request.get_json(silent=True) or {}
    res = PromoBudgetService.create_campaign(
        campaign_code=payload.get('campaign_code', ''),
        city_code=payload.get('city_code', ''),
        budget_limit_inr=float(payload.get('budget_limit_inr', 0.0)),
        min_roas_target=float(payload.get('min_roas_target', 1.5)),
    )
    return api_success(data=res, message='Campaign cap configured', status_code=201)


@promo_budget_controls_bp.route('/campaigns/<int:campaign_id>/redeem', methods=['POST'])
@login_required
@_handle_pbc_errors
def redeem_campaign(campaign_id):
    payload = request.get_json(silent=True) or {}
    res = PromoBudgetService.record_redemption(
        campaign_id=campaign_id,
        booking_ref=payload.get('booking_ref', ''),
        discount_inr=float(payload.get('discount_inr', 0.0)),
        revenue_attributed_inr=float(payload.get('revenue_attributed_inr', 0.0)),
    )
    return api_success(data=res, message='Redemption recorded', status_code=201)
