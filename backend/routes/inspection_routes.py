"""
FIXCONNECT - Doorstep Inspection Routes (/api/inspections)
Allows technicians to submit doorstep diagnosis findings with standard ₹199 fee.
"""

from flask import Blueprint, request, g
from backend.services.inspection_service import InspectionService
from backend.utils.authz import is_booking_participant
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required, technician_required

inspection_bp = Blueprint('inspections', __name__, url_prefix='/api/inspections')


@inspection_bp.route('', methods=['POST'])
@technician_required
def create_inspection():
    tech = g.current_user.technician_profile
    if not tech:
        return api_error("Technician profile not found", status_code=404)

    data = request.get_json() or {}
    booking_id = data.get('booking_id')
    if not booking_id:
        return api_error("Booking ID is required", status_code=400)

    success, result = InspectionService.record_inspection(booking_id, tech.id, data)
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message="Inspection submitted successfully", status_code=201)


@inspection_bp.route('/<booking_id>', methods=['GET'])
@login_required
def get_inspection(booking_id):
    inspection = InspectionService.get_inspection_by_booking(booking_id)
    if not inspection:
        return api_error("Inspection record not found", status_code=404)
    if not is_booking_participant(g.current_user, booking_id):
        return api_error("Access forbidden: You are not authorized to view this inspection.", status_code=403)
    return api_success(data=inspection)
