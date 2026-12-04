"""
FIXCONNECT - Appliance Digital Passport REST Blueprint (/api/appliances)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required, customer_required, login_required
from backend.utils.response import api_error, api_success
from backend.domains.appliance_passport.service import AppliancePassportService
from backend.domains.appliance_passport.validators import PassportError

appliance_passport_bp = Blueprint('appliance_passport', __name__, url_prefix='/api/appliances')


def _handle_passport_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except PassportError as exc:
            return api_error(exc.message, errors=exc.errors, status_code=exc.status_code)
    return wrapper


@appliance_passport_bp.route('', methods=['POST'])
@customer_required
@_handle_passport_errors
def register_appliance():
    created = AppliancePassportService.register_appliance(g.current_user, request.get_json(silent=True) or {})
    return api_success(data=created, message="Appliance digital passport created", status_code=201)


@appliance_passport_bp.route('/my', methods=['GET'])
@customer_required
@_handle_passport_errors
def list_my_appliances():
    rows = AppliancePassportService.list_my_appliances(g.current_user)
    return api_success(data={'appliances': rows, 'count': len(rows)})


@appliance_passport_bp.route('/<int:appliance_id>', methods=['GET'])
@login_required
@_handle_passport_errors
def get_appliance_detail(appliance_id: int):
    detail = AppliancePassportService.get_appliance_detail(appliance_id, g.current_user)
    return api_success(data=detail)


@appliance_passport_bp.route('/<int:appliance_id>/service-events', methods=['POST'])
@login_required
@_handle_passport_errors
def log_service_event(appliance_id: int):
    res = AppliancePassportService.log_service_event(
        appliance_id,
        g.current_user,
        request.get_json(silent=True) or {},
    )
    return api_success(data=res, message="Service event logged to passport", status_code=201)


@appliance_passport_bp.route('/<int:appliance_id>/ber-evaluate', methods=['POST'])
@login_required
@_handle_passport_errors
def evaluate_ber(appliance_id: int):
    payload = request.get_json(silent=True) or {}
    res = AppliancePassportService.evaluate_ber(
        appliance_id,
        g.current_user,
        proposed_repair_cost=payload.get('proposed_repair_cost', '0.00'),
    )
    return api_success(data=res)


@appliance_passport_bp.route('/<int:appliance_id>/transfer', methods=['POST'])
@customer_required
@_handle_passport_errors
def transfer_ownership(appliance_id: int):
    payload = request.get_json(silent=True) or {}
    res = AppliancePassportService.transfer_ownership(
        appliance_id,
        g.current_user,
        target_customer_email=payload.get('target_customer_email'),
        notes=payload.get('notes'),
    )
    return api_success(data=res, message="Appliance ownership transferred cleanly")


@appliance_passport_bp.route('/<int:appliance_id>/trade-in-quote', methods=['POST'])
@customer_required
@_handle_passport_errors
def create_trade_in_quote(appliance_id: int):
    payload = request.get_json(silent=True) or {}
    quote = AppliancePassportService.create_trade_in_quote(
        appliance_id,
        g.current_user,
        proposed_repair_cost=payload.get('proposed_repair_cost', '0.00'),
    )
    return api_success(data=quote, message="Certified e-waste / trade-in quote generated", status_code=201)


@appliance_passport_bp.route('/trade-in/<int:quote_id>/accept', methods=['POST'])
@customer_required
@_handle_passport_errors
def accept_trade_in_quote(quote_id: int):
    payload = request.get_json(silent=True) or {}
    res = AppliancePassportService.accept_trade_in_quote(
        quote_id,
        g.current_user,
        mode=payload.get('mode', 'TRADED_IN'),
    )
    return api_success(data=res, message="Trade-in / e-waste certificate accepted")


@appliance_passport_bp.route('/analytics/overview', methods=['GET'])
@admin_required
@_handle_passport_errors
def analytics_overview():
    return api_success(data=AppliancePassportService.analytics_overview())
