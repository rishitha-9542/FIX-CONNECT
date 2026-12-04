"""
FIXCONNECT - Spare Parts Demand Forecasting & Replenishment REST Blueprint (/api/demand-forecasting)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.demand_forecasting.service import DemandForecastingService
from backend.domains.demand_forecasting.validators import DemandForecastError
from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success

demand_forecasting_bp = Blueprint(
    'demand_forecasting',
    __name__,
    url_prefix='/api/demand-forecasting',
)


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except DemandForecastError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@demand_forecasting_bp.route('/profiles', methods=['POST'])
@admin_required
@_handle_errors
def create_profile():
    res = DemandForecastingService.create_profile(request.get_json(silent=True) or {})
    return api_success(
        data=res,
        message=f"Demand profile created for SKU {res['profile']['sku']}",
        status_code=201,
    )


@demand_forecasting_bp.route('/profiles', methods=['GET'])
@admin_required
@_handle_errors
def list_profiles():
    below_raw = request.args.get('below_rop')
    below_rop = None
    if below_raw is not None:
        below_rop = below_raw.strip().lower() in ('1', 'true', 'yes')
    active_raw = request.args.get('active', 'true')
    active_only = active_raw.strip().lower() not in ('0', 'false', 'no')

    rows = DemandForecastingService.list_profiles(
        seasonal_category=request.args.get('seasonal_category'),
        warehouse_code=request.args.get('warehouse_code'),
        abc_class=request.args.get('abc_class'),
        xyz_class=request.args.get('xyz_class'),
        below_rop=below_rop,
        active_only=active_only,
    )
    return api_success(data={'profiles': rows, 'count': len(rows)})


@demand_forecasting_bp.route('/profiles/<int:profile_id>', methods=['GET'])
@admin_required
@_handle_errors
def get_profile_detail(profile_id: int):
    res = DemandForecastingService.get_profile_detail(profile_id)
    return api_success(data=res)


@demand_forecasting_bp.route('/profiles/<int:profile_id>', methods=['PUT'])
@admin_required
@_handle_errors
def update_profile(profile_id: int):
    res = DemandForecastingService.update_profile(profile_id, request.get_json(silent=True) or {})
    return api_success(data=res, message=f"Demand profile updated for SKU {res['profile']['sku']}")


@demand_forecasting_bp.route('/profiles/<int:profile_id>/stock', methods=['PATCH'])
@admin_required
@_handle_errors
def adjust_stock(profile_id: int):
    res = DemandForecastingService.adjust_stock(profile_id, request.get_json(silent=True) or {})
    return api_success(data=res, message=f"Stock level updated for SKU {res['profile']['sku']}")


@demand_forecasting_bp.route('/profiles/<int:profile_id>/forecast', methods=['POST'])
@admin_required
@_handle_errors
def run_seasonal_forecast(profile_id: int):
    res = DemandForecastingService.run_seasonal_forecast(
        profile_id,
        request.get_json(silent=True) or {},
    )
    return api_success(
        data=res,
        message=f"Seasonal forecast run {res['run_ref']} completed",
        status_code=201,
    )


@demand_forecasting_bp.route('/profiles/<int:profile_id>/forecasts', methods=['GET'])
@admin_required
@_handle_errors
def list_profile_forecasts(profile_id: int):
    res = DemandForecastingService.list_profile_forecasts(
        profile_id,
        run_ref=request.args.get('run_ref'),
    )
    return api_success(data=res)


@demand_forecasting_bp.route('/matrix', methods=['GET'])
@admin_required
@_handle_errors
def get_abc_xyz_matrix():
    res = DemandForecastingService.get_abc_xyz_matrix(
        warehouse_code=request.args.get('warehouse_code'),
    )
    return api_success(data=res)


@demand_forecasting_bp.route('/matrix/reclassify', methods=['POST'])
@admin_required
@_handle_errors
def reclassify_abc_portfolio():
    res = DemandForecastingService.reclassify_abc_portfolio()
    return api_success(data=res, message="Portfolio ABC Pareto classification updated")


@demand_forecasting_bp.route('/replenishment/scan', methods=['POST'])
@admin_required
@_handle_errors
def scan_replenishment():
    payload = request.get_json(silent=True) or {}
    profile_id = payload.get('profile_id')
    if profile_id is not None:
        try:
            profile_id = int(profile_id)
        except (ValueError, TypeError):
            raise DemandForecastError("Invalid profile_id")
    include_planned = bool(payload.get('include_planned', False))

    res = DemandForecastingService.scan_replenishment(
        profile_id=profile_id,
        include_planned=include_planned,
    )
    return api_success(
        data=res,
        message=f"Replenishment scan created {res['created_count']} proposal(s)",
        status_code=201 if res['created_count'] > 0 else 200,
    )


@demand_forecasting_bp.route('/proposals', methods=['GET'])
@admin_required
@_handle_errors
def list_proposals():
    profile_id_raw = request.args.get('profile_id')
    profile_id = None
    if profile_id_raw is not None:
        try:
            profile_id = int(profile_id_raw)
        except (ValueError, TypeError):
            raise DemandForecastError("Invalid profile_id query parameter")

    rows = DemandForecastingService.list_proposals(
        status=request.args.get('status'),
        urgency=request.args.get('urgency'),
        profile_id=profile_id,
    )
    return api_success(data={'proposals': rows, 'count': len(rows)})


@demand_forecasting_bp.route('/proposals/<int:proposal_id>/review', methods=['POST'])
@admin_required
@_handle_errors
def review_proposal(proposal_id: int):
    proposal = DemandForecastingService.review_proposal(
        proposal_id,
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(
        data=proposal,
        message=f"Proposal {proposal['proposal_ref']} updated to {proposal['status']}",
    )
