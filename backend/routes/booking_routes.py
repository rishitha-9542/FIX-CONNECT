"""
FIXCONNECT - Booking Workflow Routes (/api/bookings)
Enforces ₹0 visit booking rule, 10-stage sequential transitions, and status timeline.
"""

from flask import Blueprint, request, g
from backend.extensions import db
from backend.models import Booking
from backend.services.booking_service import BookingService
from backend.utils.authz import is_booking_participant
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required, customer_required

booking_bp = Blueprint('bookings', __name__, url_prefix='/api/bookings')


@booking_bp.route('', methods=['GET'])
@login_required
def list_bookings():
    status_filter = request.args.get('status')
    role = getattr(g.current_user, 'role', None)
    query = Booking.query

    if role == 'CUSTOMER':
        if not g.current_user.customer_profile:
            return api_error("Customer profile not found", status_code=404)
        query = query.filter_by(customer_id=g.current_user.customer_profile.id)
    elif role == 'TECHNICIAN':
        if not g.current_user.technician_profile:
            return api_error("Technician profile not found", status_code=404)
        query = query.filter_by(technician_id=g.current_user.technician_profile.id)
    elif role != 'ADMIN':
        return api_error("Access denied", status_code=403)

    if status_filter and status_filter.upper() != 'ALL':
        query = query.filter_by(status=status_filter.upper())

    bookings = query.order_by(Booking.created_at.desc()).limit(100).all()
    return api_success(data={'bookings': [b.to_dict() for b in bookings], 'total': len(bookings)})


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
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return api_error("Booking not found", status_code=404)
    if not is_booking_participant(g.current_user, booking):
        return api_error("Access forbidden: You are not authorized to view this booking.", status_code=403)

    details = BookingService.get_booking_details(booking_id)
    return api_success(data=details)


@booking_bp.route('/<booking_id>/status', methods=['PUT'])
@login_required
def update_status(booking_id):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return api_error("Booking not found", status_code=404)
    if not is_booking_participant(g.current_user, booking):
        return api_error("Access forbidden: You are not authorized to modify this booking.", status_code=403)

    data = request.get_json() or {}
    next_status = data.get('status')
    notes = data.get('notes')

    if not next_status:
        return api_error("Target status is required", status_code=400)

    if g.current_user.role == 'CUSTOMER' and next_status != 'CANCELLED':
        return api_error("Access forbidden: Customers may only cancel bookings.", status_code=403)

    if next_status == 'CANCELLED':
        success, result = BookingService.cancel_booking(
            booking_id=booking_id,
            changed_by_user_id=g.current_user.id,
            reason=notes,
        )
    else:
        success, result = BookingService.transition_status(
            booking_id=booking_id,
            next_status=next_status,
            changed_by_user_id=g.current_user.id,
            notes=notes
        )
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message=f"Booking status updated to '{next_status}'")


@booking_bp.route('/<booking_id>/reschedule', methods=['POST'])
@login_required
def reschedule_booking(booking_id):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return api_error("Booking not found", status_code=404)
    if not is_booking_participant(g.current_user, booking):
        return api_error("Access forbidden: You are not authorized to reschedule this booking.", status_code=403)

    data = request.get_json(silent=True) or {}
    new_date = data.get('booking_date') or data.get('date')
    new_slot = data.get('time_slot')
    reason = data.get('reason')
    if not new_date or not new_slot:
        return api_error("booking_date and time_slot are required.", status_code=400)

    success, result = BookingService.reschedule_booking(
        booking_id=booking_id,
        new_date_str=new_date,
        new_time_slot=new_slot,
        changed_by_user_id=g.current_user.id,
        reason=reason,
    )
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Booking rescheduled cleanly without extra fees.")


@booking_bp.route('/<booking_id>/cancel', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return api_error("Booking not found", status_code=404)
    if not is_booking_participant(g.current_user, booking):
        return api_error("Access forbidden: You are not authorized to cancel this booking.", status_code=403)

    data = request.get_json(silent=True) or {}
    reason = data.get('reason') or data.get('notes') or "Cancelled by customer"
    success, result = BookingService.cancel_booking(
        booking_id=booking_id,
        changed_by_user_id=g.current_user.id,
        reason=reason,
    )
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Booking cancelled and technician slot released.")


@booking_bp.route('/<booking_id>/timeline', methods=['GET'])
@login_required
def get_booking_timeline(booking_id):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return api_error("Booking not found", status_code=404)
    if not is_booking_participant(g.current_user, booking):
        return api_error("Access forbidden: You are not authorized to view this timeline.", status_code=403)

    timeline = BookingService.get_booking_timeline(booking_id)
    return api_success(data=timeline)
