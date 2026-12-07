"""
FIXCONNECT - Digital Warranty Cards REST Blueprint (/api/warranty-cards)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.digital_warranty_cards.service import DigitalWarrantyService
from backend.domains.digital_warranty_cards.validators import DigitalWarrantyError
from backend.middleware.auth_middleware import login_required, roles_required
from backend.utils.response import api_error, api_success

digital_warranty_cards_bp = Blueprint(
    'digital_warranty_cards',
    __name__,
    url_prefix='/api/warranty-cards',
)


def _handle_dwc_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except DigitalWarrantyError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@digital_warranty_cards_bp.route('/overview', methods=['GET'])
@login_required
@_handle_dwc_errors
def get_overview():
    return api_success(data=DigitalWarrantyService.get_overview())


@digital_warranty_cards_bp.route('/cards', methods=['POST'])
@roles_required('ADMIN', 'TECHNICIAN')
@_handle_dwc_errors
def issue_card():
    payload = request.get_json(silent=True) or {}
    res = DigitalWarrantyService.issue_passcard(
        serial_number=payload.get('serial_number', ''),
        appliance_type=payload.get('appliance_type', ''),
        owner_user_id=int(payload.get('owner_user_id', 0)),
        coverage_months=int(payload.get('coverage_months', 12)),
    )
    return api_success(data=res, message=f"Passcard {res['card']['card_ref']} issued", status_code=201)


@digital_warranty_cards_bp.route('/cards/<int:card_id>/transfer', methods=['POST'])
@login_required
@_handle_dwc_errors
def transfer_card(card_id):
    payload = request.get_json(silent=True) or {}
    user = g.current_user
    res = DigitalWarrantyService.transfer_ownership(
        card_id=card_id,
        to_user_id=int(payload.get('to_user_id', 0)),
        actor_user_id=user.id,
        is_admin=(user.role == 'ADMIN'),
    )
    return api_success(data=res, message='Ownership transferred', status_code=201)


@digital_warranty_cards_bp.route('/cards/<int:card_id>/preclaim', methods=['POST'])
@login_required
@_handle_dwc_errors
def preclaim_check(card_id):
    payload = request.get_json(silent=True) or {}
    res = DigitalWarrantyService.verify_pre_claim(
        card_id=card_id,
        booking_ref=payload.get('booking_ref', ''),
    )
    return api_success(data=res, message='Pre-claim verified', status_code=201)
