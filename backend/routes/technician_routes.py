"""
FIXCONNECT - Technician Portal Routes (/api/technician)
Powers technician dashboard, incoming request dispatch, active job, and statement earnings.
"""

from datetime import date, datetime
from flask import Blueprint, request, g
from backend.models import Technician, Booking, BookingStatusHistory, RepairRecord, Review, Skill
from backend.models.technician_dispatch import TechnicianShiftLog, DispatchAssignmentLog  # noqa: F401
from backend.services.earnings_service import EarningsService
from backend.services.notification_service import NotificationService
from backend.services.reliability_service import ReliabilityService
from backend.services.review_service import ReviewService
from backend.services.technician_workload_fatigue_engine import workload_fatigue_service
from backend.services.fleet_dispatch_optimizer import fleet_dispatch_optimizer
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
    booking = db.session.get(Booking, booking_id)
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

    if booking.customer and booking.customer.user_id:
        NotificationService.send_notification(
            user_id=booking.customer.user_id,
            title=f"Booking #{booking.id} Accepted",
            message=f"{tech.name} confirmed your repair slot ({booking.time_slot}).",
            notification_type="BOOKING_ACCEPTED",
            link_url=f"/customer/track-booking.html?id={booking.id}",
        )

    return api_success(data=booking.to_dict(), message="Booking accepted successfully")


@technician_bp.route('/requests/<booking_id>/reject', methods=['POST'])
@technician_required
def reject_booking(booking_id):
    tech = g.current_user.technician_profile
    data = request.get_json() or {}
    reason = data.get('reason', 'Technician unavailable')

    booking = db.session.get(Booking, booking_id)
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

    if booking.customer and booking.customer.user_id:
        NotificationService.send_notification(
            user_id=booking.customer.user_id,
            title=f"Booking #{booking.id} Update",
            message=f"Selected technician could not take this slot ({reason}). Please pick another specialist.",
            notification_type="BOOKING_REJECTED",
            link_url="/customer/find-service.html",
        )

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


@technician_bp.route('/availability', methods=['PUT'])
@technician_required
def update_technician_availability():
    """Toggles technician availability status and persists live shift telemetry."""
    tech = g.current_user.technician_profile
    if not tech:
        return api_error("Technician profile not found", status_code=404)

    data = request.get_json(silent=True) or {}
    availability = str(data.get('availability') or '').strip().upper()
    if availability not in {'AVAILABLE', 'BUSY', 'OFFLINE'}:
        return api_error("availability must be AVAILABLE, BUSY, or OFFLINE.", status_code=400)

    tech.availability = availability

    shift = db.session.get(TechnicianShiftLog, tech.id)
    if shift is None:
        shift = TechnicianShiftLog(
            technician_id=tech.id,
            availability=availability,
            current_lat=float(tech.latitude or 16.5062),
            current_lon=float(tech.longitude or 80.6480),
        )
        db.session.add(shift)

    shift.availability = availability
    if data.get('vehicle_info'):
        shift.vehicle_info = str(data['vehicle_info']).strip()[:120]
    if data.get('shift_note') is not None:
        shift.shift_note = str(data['shift_note']).strip()[:255]

    for coord_field, target_attr in (('current_lat', 'current_lat'), ('current_lon', 'current_lon')):
        if data.get(coord_field) is not None:
            try:
                setattr(shift, target_attr, float(data[coord_field]))
            except (TypeError, ValueError):
                return api_error(f"{coord_field} must be numeric.", status_code=400)

    if data.get('odometer_km_today') is not None:
        try:
            km = float(data['odometer_km_today'])
            if km < 0:
                return api_error("odometer_km_today cannot be negative.", status_code=400)
            shift.odometer_km_today = km
        except (TypeError, ValueError):
            return api_error("odometer_km_today must be numeric.", status_code=400)

    db.session.commit()
    return api_success(
        data={
            'technician': tech.to_dict(),
            'shift': shift.to_dict(),
        },
        message=f"Technician availability updated to {availability}.",
    )


@technician_bp.route('/workload', methods=['GET'])
@technician_required
def get_technician_workload():
    """Returns daily fatigue scorecard, job capacity remaining, and thermal stress level."""
    tech = g.current_user.technician_profile
    if not tech:
        return api_error("Technician profile not found", status_code=404)

    date_str = request.args.get('date')
    target_date = date.today()
    if date_str:
        try:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return api_error("date must use YYYY-MM-DD format.", status_code=400)

    try:
        ambient_temp = float(request.args.get('ambient_temp_c', 32.0))
        humidity = float(request.args.get('humidity_pct', 65.0))
    except (TypeError, ValueError):
        return api_error("ambient_temp_c and humidity_pct must be numeric.", status_code=400)

    fatigue = workload_fatigue_service.compute_technician_daily_fatigue(
        technician_id=tech.id,
        target_date=target_date,
        ambient_temp_c=ambient_temp,
        relative_humidity_pct=humidity,
    )
    shift = db.session.get(TechnicianShiftLog, tech.id)
    fatigue['availability'] = tech.availability
    fatigue['shift'] = shift.to_dict() if shift else None
    return api_success(data=fatigue)


@technician_bp.route('/route-plan', methods=['GET'])
@technician_required
def get_technician_route_plan():
    """Computes an optimized 2-opt multi-stop visit route across active bookings."""
    tech = g.current_user.technician_profile
    if not tech:
        return api_error("Technician profile not found", status_code=404)

    try:
        departure_hour = float(request.args.get('departure_hour', 9.0))
    except (TypeError, ValueError):
        return api_error("departure_hour must be numeric.", status_code=400)

    active_bookings = Booking.query.filter(
        Booking.technician_id == tech.id,
        Booking.status.in_(['BOOKED', 'ACCEPTED', 'ON_THE_WAY', 'REPAIR_APPROVED']),
    ).all()

    shift = db.session.get(TechnicianShiftLog, tech.id)
    start_lat = float(shift.current_lat) if shift else float(tech.latitude or 16.5062)
    start_lon = float(shift.current_lon) if shift else float(tech.longitude or 80.6480)

    jobs_payload = [
        {
            'id': b.id,
            'lat': float(b.customer_lat or 16.5062),
            'lon': float(b.customer_lon or 80.6480),
            'customer_area': b.customer_area,
            'device_category': b.device_category,
            'service_time_min': 60.0,
            'priority': 2 if b.status == 'ACCEPTED' else 1,
        }
        for b in active_bookings
    ]

    optimized = fleet_dispatch_optimizer.solve_single_technician_route_2opt(
        start_lat=start_lat,
        start_lon=start_lon,
        jobs=jobs_payload,
        departure_hour=departure_hour,
    )
    return api_success(data=optimized)


@technician_bp.route('/completed-jobs', methods=['GET'])
@technician_required
def get_technician_completed_jobs():
    """Returns completed repair history and repair records for the technician."""
    tech = g.current_user.technician_profile
    if not tech:
        return api_error("Technician profile not found", status_code=404)

    completed = (
        Booking.query
        .filter_by(technician_id=tech.id, status='COMPLETED')
        .order_by(Booking.updated_at.desc())
        .limit(100)
        .all()
    )
    records = {
        r.booking_id: r.to_dict()
        for r in RepairRecord.query.filter_by(technician_id=tech.id).all()
    }
    items = []
    for b in completed:
        entry = b.to_dict()
        rec = records.get(b.id)
        entry['repair_record'] = rec
        entry['total_amount'] = (
            rec['total_amount']
            if rec
            else (float(b.estimate.total_amount) if getattr(b, 'estimate', None) and b.estimate.total_amount is not None else 0.0)
        )
        items.append(entry)

    return api_success(data={'completed_jobs': items, 'total': len(items)})


@technician_bp.route('/reviews', methods=['GET'])
@technician_required
def get_technician_received_reviews():
    """Returns customer ratings and testimonials received by this technician."""
    tech = g.current_user.technician_profile
    if not tech:
        return api_error("Technician profile not found", status_code=404)

    reviews = ReviewService.get_technician_reviews(tech.id)
    return api_success(data={
        'average_rating': float(tech.rating or 5.0),
        'reviews_count': len(reviews),
        'reviews': reviews,
    })


def _extract_radius_km(tech):
    """Reads technician service radius from model attribute or shift metadata."""
    direct = getattr(tech, 'service_radius_km', None)
    if direct is not None:
        return float(direct)
    shift = db.session.get(TechnicianShiftLog, tech.id)
    if shift and shift.shift_note:
        for token in shift.shift_note.split('|'):
            part = token.strip()
            if part.startswith('radius:'):
                try:
                    return max(1.0, float(part.split(':', 1)[1]))
                except (ValueError, TypeError):
                    pass
    return 10.0


def _persist_radius_km(tech, radius_km):
    """Persists service radius cleanly onto TechnicianShiftLog without breaking existing shift notes."""
    shift = db.session.get(TechnicianShiftLog, tech.id)
    if not shift:
        shift = TechnicianShiftLog(
            technician_id=tech.id,
            availability=tech.availability or 'AVAILABLE',
            current_lat=float(tech.latitude or 16.5062),
            current_lon=float(tech.longitude or 80.6480),
        )
        db.session.add(shift)

    existing_parts = []
    if shift.shift_note:
        existing_parts = [
            part.strip()
            for part in shift.shift_note.split('|')
            if part.strip() and not part.strip().startswith('radius:')
        ]
    existing_parts.append(f"radius:{radius_km:.1f}")
    shift.shift_note = ' | '.join(existing_parts)[:255]


@technician_bp.route('/service-areas', methods=['GET', 'PUT'])
@technician_required
def manage_technician_service_areas():
    """Gets or updates technician operating zone, radius, and device category skills."""
    tech = g.current_user.technician_profile
    if not tech:
        return api_error("Technician profile not found", status_code=404)

    if request.method == 'GET':
        return api_success(data={
            'base_area': tech.base_area,
            'city': tech.city,
            'service_radius_km': _extract_radius_km(tech),
            'specialty': tech.specialty,
            'inspection_fee': float(tech.inspection_fee or 199.0),
            'skills': [s.name for s in tech.skills],
        })

    data = request.get_json() or {}
    if 'base_area' in data and str(data['base_area']).strip():
        tech.base_area = str(data['base_area']).strip()
    if 'city' in data and str(data['city']).strip():
        tech.city = str(data['city']).strip()
    if 'service_radius_km' in data:
        try:
            radius_val = max(1.0, float(data['service_radius_km']))
            _persist_radius_km(tech, radius_val)
        except (ValueError, TypeError):
            return api_error("service_radius_km must be numeric", status_code=400)
    if 'skills' in data and isinstance(data['skills'], list):
        resolved_skills = []
        for raw_name in data['skills']:
            clean = str(raw_name).strip()
            if not clean:
                continue
            skill = Skill.query.filter_by(name=clean).first()
            if not skill:
                skill = Skill(
                    name=clean[:100],
                    category=clean[:100],
                    description=f"{clean} repair specialization",
                )
                db.session.add(skill)
                db.session.flush()
            resolved_skills.append(skill)
        tech.skills = resolved_skills

    db.session.commit()
    return api_success(
        data={
            'base_area': tech.base_area,
            'city': tech.city,
            'service_radius_km': _extract_radius_km(tech),
            'skills': [s.name for s in tech.skills],
        },
        message="Coverage areas and skills saved successfully",
    )

