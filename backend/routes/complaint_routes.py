"""
FIXCONNECT - Complaint & Warranty Dispute Routes (/api/complaints)
Manages customer disputes across 8 categories and 30-day warranty claims.
"""

from flask import Blueprint, request, g
from backend.extensions import db
from backend.services.complaint_service import ComplaintService
from backend.services.warranty_service import WarrantyService
from backend.models import Complaint
from backend.utils.authz import resolve_customer_id, resolve_technician_id
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required, customer_required, admin_required

complaint_bp = Blueprint('complaints', __name__, url_prefix='/api/complaints')


@complaint_bp.route('', methods=['POST'])
@customer_required
def create_complaint():
    customer = g.current_user.customer_profile
    if not customer:
        return api_error("Customer profile not found", status_code=404)

    data = request.get_json() or {}
    booking_id = data.get('booking_id')
    category = data.get('category')
    description = data.get('description', '')

    if not booking_id or not category:
        return api_error("Booking ID and category are required", status_code=400)

    success, result = ComplaintService.create_complaint(
        customer_id=customer.id,
        booking_id=booking_id,
        category=category,
        description=description
    )
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message="Dispute ticket filed successfully", status_code=201)


@complaint_bp.route('/repeat-problem', methods=['POST'])
@customer_required
def report_repeat_warranty_issue():
    customer = g.current_user.customer_profile
    if not customer:
        return api_error("Customer profile not found", status_code=404)

    data = request.get_json() or {}
    booking_id = data.get('booking_id')
    description = data.get('description', '')

    if not booking_id:
        return api_error("Original booking ID is required", status_code=400)

    success, result = WarrantyService.report_repeat_problem(
        customer_id=customer.id,
        original_booking_id=booking_id,
        description=description
    )
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message=result['message'], status_code=201)


def _is_complaint_participant(user, complaint: Complaint) -> bool:
    if user.role == 'ADMIN':
        return True
    if user.role == 'CUSTOMER':
        return complaint.customer_id == resolve_customer_id(user)
    if user.role == 'TECHNICIAN':
        return complaint.technician_id == resolve_technician_id(user)
    return False


@complaint_bp.route('/<complaint_id>', methods=['GET'])
@login_required
def get_complaint_details(complaint_id):
    complaint = db.session.get(Complaint, complaint_id)
    if not complaint:
        return api_error("Complaint not found", status_code=404)
    if not _is_complaint_participant(g.current_user, complaint):
        return api_error("Access forbidden: You are not authorized to view this complaint.", status_code=403)
    return api_success(data=complaint.to_dict())


@complaint_bp.route('/<complaint_id>/update', methods=['POST'])
@login_required
def add_update(complaint_id):
    complaint = db.session.get(Complaint, complaint_id)
    if not complaint:
        return api_error("Complaint not found", status_code=404)
    if not _is_complaint_participant(g.current_user, complaint):
        return api_error("Access forbidden: You are not authorized to update this complaint.", status_code=403)

    data = request.get_json() or {}
    message = data.get('message', '')
    status_change = data.get('status_change')
    if status_change and g.current_user.role != 'ADMIN':
        return api_error("Access forbidden: Only administrators may change complaint status.", status_code=403)

    if not message:
        return api_error("Message is required", status_code=400)

    success, result = ComplaintService.add_update(complaint_id, g.current_user.id, message, status_change)
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message="Complaint update recorded")


@complaint_bp.route('/<complaint_id>/resolve', methods=['POST'])
@admin_required
def resolve_complaint(complaint_id):
    data = request.get_json() or {}
    resolution_notes = data.get('resolution_notes', '')

    if not resolution_notes:
        return api_error("Resolution notes are required", status_code=400)

    success, result = ComplaintService.resolve_complaint(complaint_id, g.current_user.id, resolution_notes)
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message="Complaint marked as resolved")
