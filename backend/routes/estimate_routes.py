"""
FIXCONNECT - Repair Estimate Routes (/api/estimates)
Allows technicians to create transparent estimates and customers to Approve or Defer repair.
"""

from flask import Blueprint, request, g
from backend.models import Estimate
from backend.services.estimate_service import EstimateService
from backend.utils.authz import is_booking_participant
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required, technician_required, customer_required

estimate_bp = Blueprint('estimates', __name__, url_prefix='/api/estimates')


@estimate_bp.route('', methods=['POST'])
@technician_required
def create_estimate():
    tech = g.current_user.technician_profile
    if not tech:
        return api_error("Technician profile not found", status_code=404)

    data = request.get_json() or {}
    booking_id = data.get('booking_id')
    if not booking_id:
        return api_error("Booking ID is required", status_code=400)

    success, result = EstimateService.create_estimate(booking_id, tech.id, data)
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message="Estimate generated and sent to customer", status_code=201)


@estimate_bp.route('/<booking_id>/decision', methods=['POST'])
@customer_required
def respond_to_estimate(booking_id):
    customer = g.current_user.customer_profile
    if not customer:
        return api_error("Customer profile not found", status_code=404)

    data = request.get_json() or {}
    decision = data.get('decision', '')
    notes = data.get('notes', '')

    success, result = EstimateService.handle_customer_decision(booking_id, customer.id, decision, notes)
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message=f"Estimate decision recorded: {result['decision']}")


@estimate_bp.route('/<booking_id>', methods=['GET'])
@login_required
def get_estimate(booking_id):
    estimate = Estimate.query.filter_by(booking_id=booking_id).first()
    if not estimate:
        return api_error("Estimate not found", status_code=404)
    if not is_booking_participant(g.current_user, booking_id):
        return api_error("Access forbidden: You are not authorized to view this estimate.", status_code=403)
    return api_success(data=estimate.to_dict())
