"""
FIXCONNECT - Booking Workflow Routes (/api/bookings)
Enforces ₹0 visit booking rule, 10-stage sequential transitions, and status timeline.
"""

from flask import Blueprint, request, g
from backend.services.booking_service import BookingService
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required, customer_required

booking_bp = Blueprint('bookings', __name__, url_prefix='/api/bookings')


@booking_bp.route('', methods=['POST'])
@customer_required
def create_booking():
    customer = g.current_user.customer_profile
    if not customer:
        return api_error("Customer profile not found", status_code=404)

    data = request.get_json() or {}
    success, result = BookingService.create_booking(customer.id, data)
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message="Booking created successfully (Booking Fee: ₹0)", status_code=201)


@booking_bp.route('/<booking_id>', methods=['GET'])
@login_required
def get_booking(booking_id):
    details = BookingService.get_booking_details(booking_id)
    if not details:
        return api_error("Booking not found", status_code=404)
    return api_success(data=details)


@booking_bp.route('/<booking_id>/status', methods=['PUT'])
@login_required
def update_status(booking_id):
    data = request.get_json() or {}
    next_status = data.get('status')
    notes = data.get('notes')

    if not next_status:
        return api_error("Target status is required", status_code=400)

    success, result = BookingService.transition_status(
        booking_id=booking_id,
        next_status=next_status,
        changed_by_user_id=g.current_user.id,
        notes=notes
    )
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message=f"Booking status updated to '{next_status}'")
