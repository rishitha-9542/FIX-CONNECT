"""
FIXCONNECT - Reliability & Operational Incident Routes (/api/reliability)
Manages technician scorecard metrics, no-show penalties, and delay reports.
"""

from flask import Blueprint, request, g
from backend.services.reliability_service import ReliabilityService
from backend.services.failure_service import FailureService
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import customer_required, technician_required

reliability_bp = Blueprint('reliability', __name__, url_prefix='/api/reliability')


@reliability_bp.route('/<int:tech_id>', methods=['GET'])
def get_reliability_metrics(tech_id):
    rel = ReliabilityService.get_or_create_reliability(tech_id)
    return api_success(data=rel.to_dict())


@reliability_bp.route('/report-no-show', methods=['POST'])
@customer_required
def report_no_show():
    customer = g.current_user.customer_profile
    if not customer:
        return api_error("Customer profile not found", status_code=404)

    data = request.get_json() or {}
    booking_id = data.get('booking_id')
    reason = data.get('reason', 'Technician did not show up')

    if not booking_id:
        return api_error("Booking ID is required", status_code=400)

    success, result = FailureService.report_no_show(booking_id, customer.id, reason)
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message=result['message'], status_code=200)


@reliability_bp.route('/report-late', methods=['POST'])
@technician_required
def report_running_late():
    tech = g.current_user.technician_profile
    if not tech:
        return api_error("Technician profile not found", status_code=404)

    data = request.get_json() or {}
    booking_id = data.get('booking_id')
    try:
        delay = int(data.get('delay_minutes', 15))
    except ValueError:
        delay = 15
    reason = data.get('reason', 'Heavy traffic')

    if not booking_id:
        return api_error("Booking ID is required", status_code=400)

    success, result = FailureService.report_running_late(booking_id, tech.id, delay, reason)
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message=result['message'], status_code=200)
