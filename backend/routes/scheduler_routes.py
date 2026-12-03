"""
FIXCONNECT - Scheduling & Dispatch Routes (/api/scheduler)
Exposes endpoints for slot availability, travel-time estimates across Vijayawada, and slot reservations.
"""

from flask import Blueprint, request, g
from backend.extensions import db
from backend.models import Booking
from backend.models.scheduling import SlotReservation  # noqa: F401
from backend.services.scheduler_service import SchedulerService
from backend.utils.authz import is_booking_participant
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required

scheduler_bp = Blueprint('scheduler', __name__, url_prefix='/api/scheduler')


@scheduler_bp.route('/slots', methods=['GET'])
def get_available_slots():
    tech_id = request.args.get('technician_id', type=int)
    target_date = request.args.get('date')
    locality = request.args.get('locality', 'Benz Circle')

    if not tech_id or not target_date:
        return api_error("technician_id and date parameters are required", status_code=400)

    slots = SchedulerService.get_available_slots(tech_id, target_date, locality)
    return api_success(data=slots)


@scheduler_bp.route('/travel-estimate', methods=['GET'])
def get_travel_estimate():
    from_loc = request.args.get('from', 'Benz Circle')
    to_loc = request.args.get('to', 'Governorpet')

    estimate = SchedulerService.calculate_travel_estimate(from_loc, to_loc)
    return api_success(data=estimate)


@scheduler_bp.route('/reserve', methods=['POST'])
@login_required
def reserve_slot():
    data = request.get_json() or {}
    tech_id = data.get('technician_id')
    slot_date = data.get('date')
    time_slot = data.get('time_slot')
    booking_id = data.get('booking_id')
    locality = data.get('locality', 'Benz Circle')

    if not tech_id or not slot_date or not time_slot or not booking_id:
        return api_error("Missing required reservation fields", status_code=400)

    booking = db.session.get(Booking, booking_id)
    if booking and not is_booking_participant(g.current_user, booking):
        return api_error("Access forbidden: You are not authorized to reserve slots for this booking.", status_code=403)

    success, msg = SchedulerService.reserve_slot(tech_id, slot_date, time_slot, booking_id, locality)
    if not success:
        return api_error(message=msg, status_code=400)
    return api_success(message=msg)


@scheduler_bp.route('/release', methods=['POST'])
@login_required
def release_slot():
    """Frees a previously reserved technician appointment slot."""
    data = request.get_json(silent=True) or {}
    tech_id = data.get('technician_id')
    slot_date = data.get('date')
    time_slot = data.get('time_slot')
    booking_id = data.get('booking_id')

    if not tech_id or not slot_date or not time_slot:
        return api_error("technician_id, date, and time_slot are required", status_code=400)

    if booking_id:
        booking = db.session.get(Booking, booking_id)
        if booking and not is_booking_participant(g.current_user, booking):
            return api_error("Access forbidden: You cannot release another booking's slot.", status_code=403)

    released = SchedulerService.release_slot(int(tech_id), str(slot_date), str(time_slot), booking_id=booking_id)
    if not released:
        return api_error("Matching active slot reservation not found.", status_code=404)
    return api_success(message="Appointment slot released successfully.")


@scheduler_bp.route('/agenda', methods=['GET'])
@login_required
def get_daily_agenda():
    """Returns a technician's daily route schedule and transit buffer legs."""
    target_date = request.args.get('date')
    if not target_date:
        return api_error("date parameter is required (YYYY-MM-DD).", status_code=400)

    requested_tech_id = request.args.get('technician_id', type=int)
    if g.current_user.role == 'TECHNICIAN' and g.current_user.technician_profile:
        tech_id = requested_tech_id or g.current_user.technician_profile.id
        if tech_id != g.current_user.technician_profile.id:
            return api_error("Access forbidden: Technicians can only inspect their own agenda.", status_code=403)
    elif g.current_user.role == 'ADMIN':
        if not requested_tech_id:
            return api_error("technician_id query parameter is required for admin agenda lookup.", status_code=400)
        tech_id = requested_tech_id
    else:
        return api_error("Access forbidden: Agenda access is restricted to technicians and admins.", status_code=403)

    agenda = SchedulerService.get_technician_daily_agenda(tech_id, target_date)
    return api_success(data=agenda)
