"""
FIXCONNECT - 30-Day Warranty Routes (/api/warranty)
Exposes endpoints for checking repair warranty status and filing zero-fee revisit claims.
"""

from flask import Blueprint, request, g
from backend.services.warranty_service import WarrantyService
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required

warranty_bp = Blueprint('warranty', __name__, url_prefix='/api/warranty')


@warranty_bp.route('/status', methods=['GET'])
def check_status():
    completed_at = request.args.get('completed_at')
    if not completed_at:
        return api_error("completed_at timestamp parameter is required", status_code=400)
    info = WarrantyService.check_warranty_status(completed_at)
    return api_success(data=info)


@warranty_bp.route('/claims', methods=['POST'])
@login_required
def file_claim():
    data = request.get_json() or {}
    orig_booking = data.get('original_booking_id')
    tech_id = data.get('technician_id', 1)
    symptom = data.get('symptom', '')
    desc = data.get('description', '')
    completed_at = data.get('completed_at', '')

    if not orig_booking or not symptom:
        return api_error("original_booking_id and symptom are required", status_code=400)

    success, result = WarrantyService.file_warranty_claim(
        original_booking_id=orig_booking,
        customer_id=g.current_user.id,
        technician_id=tech_id,
        symptom=symptom,
        description=desc,
        completed_at_iso=completed_at
    )
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="30-day warranty revisit claim approved at ₹0 fee", status_code=201)


@warranty_bp.route('/my-claims', methods=['GET'])
@login_required
def get_my_claims():
    claims = WarrantyService.list_claims_for_customer(g.current_user.id)
    return api_success(data=claims)
