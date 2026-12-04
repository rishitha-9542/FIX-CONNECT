"""
FIXCONNECT - Complaint & Warranty Dispute Routes (/api/complaints)
Manages customer disputes across 8 categories and 30-day warranty claims.
"""

from flask import Blueprint, request, g
from backend.extensions import db
from backend.services.complaint_service import ComplaintService
from backend.services.complaint_sla_escalation_engine import complaint_sla_engine
from backend.services.warranty_service import WarrantyService
from backend.models import Complaint, ComplaintEscalationLog, ComplaintCompensationVoucher
from backend.utils.authz import resolve_customer_id, resolve_technician_id
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required, customer_required, admin_required

complaint_bp = Blueprint('complaints', __name__, url_prefix='/api/complaints')


@complaint_bp.route('', methods=['GET'])
@login_required
def list_complaints():
    status = request.args.get('status')
    category = request.args.get('category')
    role = getattr(g.current_user, 'role', None)

    customer_id = None
    technician_id = None
    if role == 'CUSTOMER' and g.current_user.customer_profile:
        customer_id = g.current_user.customer_profile.id
    elif role == 'TECHNICIAN' and g.current_user.technician_profile:
        technician_id = g.current_user.technician_profile.id
    elif role != 'ADMIN':
        return api_error("Access denied", status_code=403)

    result = ComplaintService.list_complaints(
        status=status,
        category=category,
        customer_id=customer_id,
        technician_id=technician_id,
    )
    return api_success(data=result)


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
    if not ComplaintService.can_access_complaint(complaint, g.current_user) and not _is_complaint_participant(g.current_user, complaint):
        return api_error("Not authorized to access this complaint", status_code=403)

    payload = complaint.to_dict()
    loyalty = (
        complaint.customer.loyalty_tier
        if complaint.customer and hasattr(complaint.customer, 'loyalty_tier') and complaint.customer.loyalty_tier
        else "STANDARD"
    )
    payload['sla_performance'] = complaint_sla_engine.calculate_sla_timelines(
        complaint.created_at,
        complaint.category,
        loyalty,
        complaint.description or '',
    )
    payload['escalation_logs'] = [
        log.to_dict()
        for log in ComplaintEscalationLog.query
        .filter_by(complaint_id=complaint.id)
        .order_by(ComplaintEscalationLog.created_at.asc())
        .all()
    ]
    payload['compensation_vouchers'] = [
        voucher.to_dict()
        for voucher in ComplaintCompensationVoucher.query
        .filter_by(complaint_id=complaint.id)
        .order_by(ComplaintCompensationVoucher.issued_at.desc())
        .all()
    ]
    return api_success(data=payload)


@complaint_bp.route('/<complaint_id>/update', methods=['POST'])
@login_required
def add_update(complaint_id):
    complaint = db.session.get(Complaint, complaint_id)
    if not complaint:
        return api_error("Complaint not found", status_code=404)
    if not ComplaintService.can_access_complaint(complaint, g.current_user) and not _is_complaint_participant(g.current_user, complaint):
        return api_error("Not authorized to update this complaint", status_code=403)

    data = request.get_json() or {}
    message = data.get('message', '')
    status_change = data.get('status_change')
    if status_change and getattr(g.current_user, 'role', None) != 'ADMIN':
        return api_error("Only administrators can change complaint status directly", status_code=403)

    if not message:
        return api_error("Message is required", status_code=400)

    success, result = ComplaintService.add_update(complaint_id, g.current_user.id, message, status_change)
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message="Complaint update recorded")


@complaint_bp.route('/<complaint_id>/escalate', methods=['POST'])
@admin_required
def escalate_complaint(complaint_id):
    data = request.get_json() or {}
    target_level = data.get('target_level')
    reason = data.get('reason', 'Operations escalation required')

    success, result = complaint_sla_engine.escalate_complaint(
        complaint_id=complaint_id,
        target_level=target_level,
        reason=reason,
        actor_user_id=g.current_user.id,
    )
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message="Complaint escalated cleanly")


@complaint_bp.route('/<complaint_id>/evidence-binder', methods=['GET'])
@login_required
def get_complaint_evidence_binder(complaint_id):
    complaint = db.session.get(Complaint, complaint_id)
    if not complaint:
        return api_error("Complaint not found", status_code=404)
    if not ComplaintService.can_access_complaint(complaint, g.current_user):
        return api_error("Not authorized to access complaint evidence binder", status_code=403)

    binder = complaint_sla_engine.generate_dispute_evidence_binder(complaint_id)
    if 'error' in binder:
        return api_error(binder['error'], status_code=404)
    return api_success(data=binder)


@complaint_bp.route('/<complaint_id>/compensate', methods=['POST'])
@admin_required
def issue_complaint_compensation(complaint_id):
    success, result = complaint_sla_engine.issue_compensation_voucher(
        complaint_id=complaint_id,
        actor_user_id=g.current_user.id,
    )
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Compensation voucher issued")


@complaint_bp.route('/sla-sweep', methods=['POST'])
@admin_required
def trigger_complaint_sla_sweep():
    summary = complaint_sla_engine.process_automated_escalation_sweep(actor_user_id=g.current_user.id)
    return api_success(data=summary, message="SLA escalation sweep completed")


@complaint_bp.route('/<complaint_id>/resolve', methods=['POST'])
@admin_required
def resolve_complaint(complaint_id):
    data = request.get_json() or {}
    resolution_notes = data.get('resolution_notes', '')
    issue_compensation = bool(data.get('issue_compensation', False))

    if not resolution_notes:
        return api_error("Resolution notes are required", status_code=400)

    success, result = ComplaintService.resolve_complaint(
        complaint_id,
        g.current_user.id,
        resolution_notes,
        issue_compensation=issue_compensation,
    )
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message="Complaint marked as resolved")
