"""
FIXCONNECT - 30-Day Warranty Routes (/api/warranty)
Exposes endpoints for checking repair warranty status and filing zero-fee revisit claims.
"""

from flask import Blueprint, request, g
from backend.extensions import db
from backend.models import Booking, WarrantyCertificate
from backend.services.warranty_service import WarrantyService
from backend.utils.authz import is_booking_participant, resolve_customer_id
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required, customer_required, admin_required

warranty_bp = Blueprint('warranty', __name__, url_prefix='/api/warranty')


@warranty_bp.route('/status', methods=['GET'])
def check_status():
    completed_at = request.args.get('completed_at')
    if not completed_at:
        return api_error("completed_at timestamp parameter is required", status_code=400)
    info = WarrantyService.check_warranty_status(completed_at)
    return api_success(data=info)


@warranty_bp.route('/claims', methods=['POST'])
@customer_required
def file_claim():
    cust_id = resolve_customer_id(g.current_user)
    if cust_id is None:
        return api_error("Customer profile not found", status_code=404)

    data = request.get_json() or {}
    orig_booking = data.get('original_booking_id')
    tech_id = data.get('technician_id', 1)
    symptom = data.get('symptom', '')
    desc = data.get('description', '')
    completed_at = data.get('completed_at', '')

    if not orig_booking or not symptom:
        return api_error("original_booking_id and symptom are required", status_code=400)

    booking = db.session.get(Booking, orig_booking)
    if booking:
        if not is_booking_participant(g.current_user, booking):
            return api_error("Unauthorized: You can only file warranty claims for your own bookings.", status_code=403)
        tech_id = booking.technician_id

    success, result = WarrantyService.file_warranty_claim(
        original_booking_id=orig_booking,
        customer_id=cust_id,
        technician_id=tech_id,
        symptom=symptom,
        description=desc,
        completed_at_iso=completed_at
    )
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="30-day warranty revisit claim approved at ₹0 fee", status_code=201)


@warranty_bp.route('/my-claims', methods=['GET'])
@customer_required
def get_my_claims():
    cid = resolve_customer_id(g.current_user) or g.current_user.id
    claims = WarrantyService.list_claims_for_customer(cid)
    if cid != g.current_user.id:
        legacy_claims = WarrantyService.list_claims_for_customer(g.current_user.id)
        seen = {c['claim_id'] for c in claims}
        claims.extend(c for c in legacy_claims if c['claim_id'] not in seen)
    return api_success(data=claims)


@warranty_bp.route('/portfolio', methods=['GET'])
@login_required
def get_warranty_portfolio():
    cid = g.current_user.customer_profile.id if g.current_user.customer_profile else g.current_user.id
    portfolio = WarrantyService.get_repair_history_portfolio(cid, user_id=g.current_user.id)
    return api_success(data=portfolio)


@warranty_bp.route('/certificates/<booking_id>', methods=['POST'])
@login_required
def issue_warranty_certificate(booking_id):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return api_error(f"Booking '{booking_id}' not found", status_code=404)

    role = getattr(g.current_user, 'role', None)
    is_owner = (
        role == 'ADMIN'
        or (g.current_user.customer_profile and g.current_user.customer_profile.id == booking.customer_id)
        or (g.current_user.technician_profile and g.current_user.technician_profile.id == booking.technician_id)
    )
    if not is_owner:
        return api_error("Not authorized to issue warranty certificate for this booking", status_code=403)

    data = request.get_json(silent=True) or {}
    ok, result = WarrantyService.issue_repair_certificate(
        booking_id=booking_id,
        work_summary=data.get('work_summary'),
        parts_covered=data.get('parts_covered'),
        coverage_days=int(data.get('coverage_days', 30)),
    )
    if not ok:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Warranty certificate ready", status_code=201)


@warranty_bp.route('/certificates/<certificate_id>/verify', methods=['GET'])
def verify_warranty_certificate(certificate_id):
    ok, result = WarrantyService.verify_certificate(certificate_id)
    if not ok:
        return api_error(message=result, status_code=404)
    return api_success(data=result)


@warranty_bp.route('/claims', methods=['GET'])
@login_required
def list_warranty_claims():
    if getattr(g.current_user, 'role', None) == 'ADMIN':
        return api_success(data=WarrantyService.list_all_claims())
    cid = g.current_user.customer_profile.id if g.current_user.customer_profile else g.current_user.id
    return api_success(data=WarrantyService.list_claims_for_customer(cid))


@warranty_bp.route('/claims/<claim_id>/advance', methods=['POST'])
@admin_required
def advance_warranty_claim(claim_id):
    data = request.get_json() or {}
    new_status = data.get('status')
    notes = data.get('notes', '')
    if not new_status:
        return api_error("status is required", status_code=400)

    ok, result = WarrantyService.advance_claim_workflow(
        claim_id=claim_id,
        new_status=new_status,
        notes=notes,
        actor_user_id=g.current_user.id,
    )
    if not ok:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Warranty claim workflow updated")
