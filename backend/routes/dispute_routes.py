"""
FIXCONNECT - Dispute & Arbitration Routes (/api/disputes)
Exposes endpoints for customer claim filing, evidence uploads, technician counter-filings, and admin settlement rulings.
"""

from flask import Blueprint, request, g
from backend.extensions import db
from backend.models import Booking
from backend.services.dispute_service import DisputeService
from backend.utils.authz import is_booking_participant, resolve_customer_id, resolve_technician_id
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required, admin_required, customer_required

dispute_bp = Blueprint('disputes', __name__, url_prefix='/api/disputes')


def _is_dispute_participant(user, dispute: dict) -> bool:
    if user.role == 'ADMIN':
        return True
    if user.role == 'CUSTOMER':
        cust_id = resolve_customer_id(user)
        return cust_id is not None and dispute.get('customer_id') == cust_id
    if user.role == 'TECHNICIAN':
        tech_id = resolve_technician_id(user)
        return tech_id is not None and dispute.get('technician_id') == tech_id
    return False


@dispute_bp.route('', methods=['POST'])
@customer_required
def file_dispute():
    data = request.get_json() or {}
    booking_id = data.get('booking_id')
    technician_id = data.get('technician_id')
    dispute_type = data.get('dispute_type', 'POOR_REPAIR_QUALITY')
    title = data.get('title', '')
    description = data.get('description', '')
    claimed_amount = data.get('claimed_amount', 0.0)
    severity = data.get('severity', 'MEDIUM')
    initial_evidence = data.get('evidence', [])

    cust_id = resolve_customer_id(g.current_user)
    if cust_id is None:
        return api_error("Customer profile not found", status_code=404)

    booking = db.session.get(Booking, booking_id) if booking_id else None
    if booking:
        if not is_booking_participant(g.current_user, booking):
            return api_error("Unauthorized: You can only file disputes for your own bookings.", status_code=403)
        technician_id = booking.technician_id

    success, result = DisputeService.file_dispute(
        booking_id=booking_id,
        customer_id=cust_id,
        technician_id=technician_id,
        dispute_type=dispute_type,
        title=title,
        description=description,
        claimed_amount=claimed_amount,
        severity=severity,
        initial_evidence=initial_evidence
    )
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Dispute filed successfully", status_code=201)


@dispute_bp.route('/<dispute_id>', methods=['GET'])
@login_required
def get_dispute(dispute_id):
    dispute = DisputeService.get_dispute(dispute_id)
    if not dispute:
        return api_error("Dispute record not found", status_code=404)

    if not _is_dispute_participant(g.current_user, dispute):
        return api_error("Unauthorized access to this dispute", status_code=403)

    return api_success(data=dispute)


@dispute_bp.route('/<dispute_id>/evidence', methods=['POST'])
@login_required
def add_dispute_evidence(dispute_id):
    dispute = DisputeService.get_dispute(dispute_id)
    if not dispute:
        return api_error("Dispute record not found", status_code=404)
    if not _is_dispute_participant(g.current_user, dispute):
        return api_error("Unauthorized access to attach evidence to this dispute", status_code=403)

    uploader_id = (
        resolve_customer_id(g.current_user)
        if g.current_user.role == 'CUSTOMER'
        else resolve_technician_id(g.current_user) or g.current_user.id
    )
    data = request.get_json() or {}
    success, result = DisputeService.add_evidence(
        dispute_id=dispute_id,
        uploader_role=g.current_user.role,
        uploader_id=uploader_id,
        evidence_type=data.get('evidence_type', 'PHOTO'),
        title=data.get('title', 'Evidence Document'),
        file_path_or_url=data.get('uri', ''),
        notes=data.get('notes', '')
    )
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Evidence attached successfully")


@dispute_bp.route('/<dispute_id>/messages', methods=['POST'])
@login_required
def add_dispute_message(dispute_id):
    dispute = DisputeService.get_dispute(dispute_id)
    if not dispute:
        return api_error("Dispute record not found", status_code=404)
    if not _is_dispute_participant(g.current_user, dispute):
        return api_error("Unauthorized access to post messages in this dispute", status_code=403)

    data = request.get_json() or {}
    message = data.get('message', '').strip()
    if not message:
        return api_error("Message content is required", status_code=400)

    sender_name = g.current_user.email
    sender_id = g.current_user.id
    if g.current_user.customer_profile:
        sender_name = g.current_user.customer_profile.name
        sender_id = g.current_user.customer_profile.id
    elif g.current_user.technician_profile:
        sender_name = g.current_user.technician_profile.name
        sender_id = g.current_user.technician_profile.id

    success, result = DisputeService.add_message(
        dispute_id=dispute_id,
        sender_role=g.current_user.role,
        sender_id=sender_id,
        sender_name=sender_name,
        message=message
    )
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Message posted to dispute mediation log")


@dispute_bp.route('/<dispute_id>/resolve', methods=['POST'])
@admin_required
def resolve_dispute(dispute_id):
    data = request.get_json() or {}
    decision = data.get('decision', 'SETTLED_CUSTOMER_REFUND')
    refund_amount = data.get('refund_customer_amount', 0.0)
    penalty_points = data.get('technician_penalty_points', 0)
    notes = data.get('arbitration_notes', '')

    success, result = DisputeService.resolve_dispute(
        dispute_id=dispute_id,
        admin_id=g.current_user.id,
        decision=decision,
        refund_customer_amount=refund_amount,
        technician_penalty_points=penalty_points,
        arbitration_notes=notes
    )
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Dispute resolved and ruling committed")


@dispute_bp.route('', methods=['GET'])
@login_required
def list_disputes():
    user = g.current_user
    status = request.args.get('status')
    dispute_type = request.args.get('type')

    if user.role == 'ADMIN':
        disputes = DisputeService.list_disputes(status=status, dispute_type=dispute_type)
    elif user.role == 'CUSTOMER':
        cust_id = resolve_customer_id(user)
        disputes = DisputeService.list_disputes(customer_id=cust_id, status=status, dispute_type=dispute_type) if cust_id is not None else []
    elif user.role == 'TECHNICIAN':
        tech_id = resolve_technician_id(user)
        disputes = DisputeService.list_disputes(technician_id=tech_id, status=status, dispute_type=dispute_type) if tech_id is not None else []
    else:
        disputes = []

    return api_success(data=disputes)
