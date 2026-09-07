"""
FIXCONNECT - Technician Portal Routes (/api/technician)
Powers technician dashboard, incoming request dispatch, active job, and statement earnings.
"""

from flask import Blueprint, request, g
from backend.models import Technician, Booking, BookingStatusHistory
from backend.services.earnings_service import EarningsService
from backend.services.reliability_service import ReliabilityService
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import technician_required
from backend.extensions import db

technician_bp = Blueprint('technician', __name__, url_prefix='/api/technician')


@technician_bp.route('/dashboard', methods=['GET'])
@technician_required
def get_technician_dashboard():
    tech = g.current_user.technician_profile
    if not tech:
        return api_error("Technician profile not found", status_code=404)

    # Incoming requests
    new_requests = Booking.query.filter_by(
        technician_id=tech.id,
        status='BOOKED'
    ).order_by(Booking.created_at.desc()).all()

    # Active jobs
    active_jobs = Booking.query.filter(
        Booking.technician_id == tech.id,
        Booking.status.in_(['ACCEPTED', 'ON_THE_WAY', 'ARRIVED', 'INSPECTION_STARTED', 'INSPECTION_COMPLETED', 'WAITING_FOR_APPROVAL', 'REPAIR_APPROVED', 'REPAIR_IN_PROGRESS'])
    ).order_by(Booking.booking_date.asc()).all()

    # Earnings
    earnings_summary = EarningsService.get_technician_earnings(tech.id)

    return api_success(data={
        'technician': tech.to_dict(),
        'kpis': {
            'new_requests_count': len(new_requests),
            'active_jobs_count': len(active_jobs),
            'completed_jobs': tech.completed_jobs,
            'rating': float(tech.rating),
            'reliability_score': tech.reliability_score,
            'net_earnings': earnings_summary.get('net_payout', 0.0)
        },
        'active_job': active_jobs[0].to_dict() if active_jobs else None,
        'new_requests': [b.to_dict() for b in new_requests]
    })


@technician_bp.route('/requests', methods=['GET'])
@technician_required
def get_booking_requests():
    tech = g.current_user.technician_profile
    requests_list = Booking.query.filter_by(
        technician_id=tech.id,
        status='BOOKED'
    ).order_by(Booking.created_at.desc()).all()
    return api_success(data=[b.to_dict() for b in requests_list])


@technician_bp.route('/requests/<booking_id>/accept', methods=['POST'])
@technician_required
def accept_booking(booking_id):
    tech = g.current_user.technician_profile
    booking = Booking.query.get(booking_id)
    if not booking:
        return api_error("Booking not found", status_code=404)

    if booking.technician_id != tech.id:
        return api_error("Unauthorized", status_code=403)

    if booking.status != 'BOOKED':
        return api_error(f"Cannot accept booking in status '{booking.status}'", status_code=400)

    booking.status = 'ACCEPTED'
    history = BookingStatusHistory(
        booking_id=booking.id,
        from_status='BOOKED',
        to_status='ACCEPTED',
        changed_by_user_id=tech.user_id,
        notes=f"Technician {tech.name} accepted booking."
    )
    db.session.add(history)
    db.session.commit()

    return api_success(data=booking.to_dict(), message="Booking accepted successfully")


@technician_bp.route('/requests/<booking_id>/reject', methods=['POST'])
@technician_required
def reject_booking(booking_id):
    tech = g.current_user.technician_profile
    data = request.get_json() or {}
    reason = data.get('reason', 'Technician unavailable')

    booking = Booking.query.get(booking_id)
    if not booking:
        return api_error("Booking not found", status_code=404)

    if booking.technician_id != tech.id:
        return api_error("Unauthorized", status_code=403)

    booking.status = 'CANCELLED'
    booking.cancellation_reason = f"Technician rejected: {reason}"
    history = BookingStatusHistory(
        booking_id=booking.id,
        from_status='BOOKED',
        to_status='CANCELLED',
        changed_by_user_id=tech.user_id,
        notes=f"Technician rejected request. Reason: {reason}"
    )
    db.session.add(history)

    # Slight cancellation rate impact
    rel = ReliabilityService.get_or_create_reliability(tech.id)
    rel.cancellations += 1
    ReliabilityService.recalculate_score(tech.id)

    db.session.commit()
    return api_success(message="Booking request declined")


@technician_bp.route('/active-job', methods=['GET'])
@technician_required
def get_active_job():
    tech = g.current_user.technician_profile
    active = Booking.query.filter(
        Booking.technician_id == tech.id,
        Booking.status.in_(['ACCEPTED', 'ON_THE_WAY', 'ARRIVED', 'INSPECTION_STARTED', 'INSPECTION_COMPLETED', 'WAITING_FOR_APPROVAL', 'REPAIR_APPROVED', 'REPAIR_IN_PROGRESS'])
    ).first()

    if not active:
        return api_success(data=None, message="No active job in progress")

    from backend.services.booking_service import BookingService
    return api_success(data=BookingService.get_booking_details(active.id))


@technician_bp.route('/earnings', methods=['GET'])
@technician_required
def get_technician_earnings():
    tech = g.current_user.technician_profile
    return api_success(data=EarningsService.get_technician_earnings(tech.id))


@technician_bp.route('/reliability', methods=['GET'])
@technician_required
def get_technician_reliability():
    tech = g.current_user.technician_profile
    rel = ReliabilityService.get_or_create_reliability(tech.id)
    return api_success(data=rel.to_dict())


@technician_bp.route('/profile', methods=['GET', 'PUT'])
@technician_required
def manage_technician_profile():
    tech = g.current_user.technician_profile
    if not tech:
        return api_error("Technician profile not found", status_code=404)

    if request.method == 'GET':
        return api_success(data=tech.to_dict())

    # PUT update
    data = request.get_json() or {}
    if 'name' in data and data['name'].strip():
        tech.name = data['name'].strip()
    if 'specialty' in data and data['specialty'].strip():
        tech.specialty = data['specialty'].strip()
    if 'phone' in data and g.current_user and data['phone'].strip():
        g.current_user.phone = data['phone'].strip()
    if 'experience_years' in data:
        try:
            tech.experience_years = int(data['experience_years'])
        except (ValueError, TypeError):
            pass
    if 'base_area' in data and data['base_area'].strip():
        tech.base_area = data['base_area'].strip()
    if 'city' in data and data['city'].strip():
        tech.city = data['city'].strip()

    db.session.commit()
    return api_success(data=tech.to_dict(), message="Technician profile updated successfully")

