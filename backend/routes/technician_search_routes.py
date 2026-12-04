"""
FIXCONNECT - Technician Search & Discovery Routes (/api/technicians)
Serves nearby technician discovery via pure Python Haversine formula and multi-factor ranking.
ZERO external map APIs.
"""

from flask import Blueprint, request, g
from backend.extensions import db
from backend.models import Technician, Booking, BookingStatusHistory
from backend.models.technician_dispatch import TechnicianShiftLog, DispatchAssignmentLog
from backend.services.location_service import LocationService
from backend.services.recommendation_service import RecommendationService
from backend.services.review_service import ReviewService
from backend.services.earnings_service import EarningsService
from backend.services.technician_workload_fatigue_engine import workload_fatigue_service
from backend.services.fleet_dispatch_optimizer import fleet_dispatch_optimizer
from backend.middleware.auth_middleware import roles_required
from backend.utils.response import api_success, api_error

technician_search_bp = Blueprint('technician_search', __name__, url_prefix='/api/technicians')


@technician_search_bp.route('', methods=['GET'])
def list_technicians():
    technicians = Technician.query.filter_by(status='ACTIVE').all()
    return api_success(data=[t.to_dict() for t in technicians])


@technician_search_bp.route('/nearby', methods=['GET'])
def find_nearby():
    try:
        lat = float(request.args.get('lat', 16.5062))
        lon = float(request.args.get('lon', 80.6480))
        radius = float(request.args.get('radius_km', 15.0))
    except ValueError:
        return api_error("Invalid coordinate parameters", status_code=400)

    category = request.args.get('category')
    available_only = request.args.get('available_only', 'false').lower() == 'true'

    nearby_techs = LocationService.get_technicians_in_proximity(
        customer_lat=lat,
        customer_lon=lon,
        radius_km=radius,
        category=category,
        available_only=available_only
    )
    return api_success(data=nearby_techs)


@technician_search_bp.route('/recommend', methods=['GET'])
def recommend_technicians():
    try:
        lat = float(request.args.get('lat', 16.5062))
        lon = float(request.args.get('lon', 80.6480))
        radius = float(request.args.get('radius_km', 20.0))
    except ValueError:
        return api_error("Invalid coordinate parameters", status_code=400)

    category = request.args.get('category')
    sort_by = request.args.get('sort_by', 'best_match')
    skills_raw = request.args.get('skills')
    problem = request.args.get('problem')

    skills_list = [s.strip() for s in skills_raw.split(',') if s.strip()] if skills_raw else None

    recommendations = RecommendationService.rank_technicians(
        customer_lat=lat,
        customer_lon=lon,
        device_category=category,
        required_skills=skills_list,
        problem_description=problem,
        radius_km=radius,
        sort_by=sort_by
    )
    return api_success(data=recommendations)



@technician_search_bp.route('/<int:tech_id>', methods=['GET'])
def get_technician_profile(tech_id):
    tech = Technician.query.get(tech_id)
    if not tech:
        return api_error("Technician not found", status_code=404)

    profile = tech.to_dict()
    profile['reviews'] = ReviewService.get_technician_reviews(tech_id)
    profile['service_areas'] = [sa.to_dict() for sa in tech.service_areas]
    return api_success(data=profile)


@technician_search_bp.route('/dispatch/evaluate', methods=['POST'])
@roles_required('ADMIN')
def evaluate_fair_dispatch():
    """Ranks eligible active technicians factoring fatigue safety and travel proximity."""
    data = request.get_json(silent=True) or {}
    appliance_type = str(data.get('device_category') or data.get('appliance_type') or 'STANDARD_INSPECTION')
    try:
        cust_lat = float(data.get('lat', 16.5062))
        cust_lon = float(data.get('lon', 80.6480))
        current_hour = float(data.get('hour', 14.0))
    except (TypeError, ValueError):
        return api_error("lat, lon, and hour must be valid numbers.", status_code=400)

    candidates = Technician.query.filter(
        Technician.status == 'ACTIVE',
        Technician.availability == 'AVAILABLE',
    ).all()

    distance_map = {}
    transit_map = {}
    for tech in candidates:
        shift = db.session.get(TechnicianShiftLog, tech.id)
        t_lat = float(shift.current_lat) if shift else float(tech.latitude or 16.5062)
        t_lon = float(shift.current_lon) if shift else float(tech.longitude or 80.6480)
        est = fleet_dispatch_optimizer.estimate_travel_time_minutes(t_lat, t_lon, cust_lat, cust_lon, current_hour)
        distance_map[tech.id] = est['estimated_road_distance_km']
        transit_map[tech.id] = est['transit_minutes']

    ranked = workload_fatigue_service.evaluate_fair_dispatch_priority(
        candidate_technicians=candidates,
        job_appliance_type=appliance_type,
        job_distance_km_map=distance_map,
    )
    for item in ranked:
        item['estimated_transit_minutes'] = transit_map.get(item['technician_id'], 15.0)

    return api_success(data={
        'evaluated_candidates': len(candidates),
        'eligible_ranked_count': len(ranked),
        'candidates': ranked,
    })


@technician_search_bp.route('/dispatch/assign', methods=['POST'])
@roles_required('ADMIN')
def dispatch_assign_technician():
    """Assigns or reassigns a booking to a technician while enforcing fatigue safety limits."""
    data = request.get_json(silent=True) or {}
    booking_id = str(data.get('booking_id') or '').strip()
    force = bool(data.get('force', False))
    try:
        tech_id = int(data.get('technician_id'))
    except (TypeError, ValueError):
        return api_error("booking_id and valid integer technician_id are required.", status_code=400)

    booking = db.session.get(Booking, booking_id)
    if not booking:
        return api_error("Booking not found.", status_code=404)
    tech = db.session.get(Technician, tech_id)
    if not tech:
        return api_error("Technician not found.", status_code=404)

    fatigue = workload_fatigue_service.compute_technician_daily_fatigue(tech.id)
    if not fatigue.get('dispatch_allowed', True) and not force:
        return api_error(
            f"Safety lockout: Technician {tech.name} is EXHAUSTED (fatigue {fatigue['fatigue_score']}/100). Pass force=true to override.",
            status_code=409,
        )

    shift = db.session.get(TechnicianShiftLog, tech.id)
    t_lat = float(shift.current_lat) if shift else float(tech.latitude or 16.5062)
    t_lon = float(shift.current_lon) if shift else float(tech.longitude or 80.6480)
    est = fleet_dispatch_optimizer.estimate_travel_time_minutes(
        t_lat,
        t_lon,
        float(booking.customer_lat or 16.5062),
        float(booking.customer_lon or 80.6480),
        14.0,
    )

    prev_tech_id = booking.technician_id
    booking.technician_id = tech.id
    history = BookingStatusHistory(
        booking_id=booking.id,
        from_status=booking.status,
        to_status=booking.status,
        changed_by_user_id=g.current_user.id,
        notes=f"Dispatch reassigned from Technician #{prev_tech_id} to #{tech.id} ({tech.name}).",
    )
    audit = DispatchAssignmentLog(
        booking_id=booking.id,
        technician_id=tech.id,
        composite_priority_score=float(data.get('composite_priority_score', est['estimated_road_distance_km'])),
        fatigue_score=float(fatigue['fatigue_score']),
        transit_minutes=float(est['transit_minutes']),
        assigned_by_user_id=g.current_user.id,
        notes=str(data.get('notes') or 'Admin fleet dispatch assignment'),
    )
    db.session.add_all([history, audit])
    db.session.commit()

    return api_success(data={
        'booking_id': booking.id,
        'technician_id': tech.id,
        'technician_name': tech.name,
        'fatigue_level': fatigue['fatigue_level'],
        'transit_minutes': est['transit_minutes'],
        'dispatch_log': audit.to_dict(),
    }, message=f"Dispatched booking {booking.id} to {tech.name}.")


@technician_search_bp.route('/fleet/overview', methods=['GET'])
@roles_required('ADMIN')
def get_fleet_overview():
    """Live field fleet telemetry, odometer fuel TA/DA (Rs 3.50/km), and workforce equity Gini."""
    technicians = Technician.query.filter_by(status='ACTIVE').all()
    fleet_rows = []
    earnings_list = []
    total_km = 0.0
    total_fuel = 0.0

    for tech in technicians:
        shift = db.session.get(TechnicianShiftLog, tech.id)
        fatigue = workload_fatigue_service.compute_technician_daily_fatigue(tech.id)
        earn = EarningsService.get_technician_earnings(tech.id)
        net_earn = float(earn.get('net_payout', 0.0))
        earnings_list.append(net_earn)

        km = float(shift.odometer_km_today) if shift else float(fatigue.get('estimated_driving_km', 0.0))
        fuel = round(km * TechnicianShiftLog.FUEL_ALLOWANCE_RATE_INR_PER_KM, 2)
        total_km += km
        total_fuel += fuel

        fleet_rows.append({
            'technician_id': tech.id,
            'name': tech.name,
            'vehicle': shift.vehicle_info if shift else 'Assigned Service Two-Wheeler',
            'ward': tech.base_area,
            'availability': tech.availability,
            'lat': float(shift.current_lat) if shift else float(tech.latitude or 16.5062),
            'lon': float(shift.current_lon) if shift else float(tech.longitude or 80.6480),
            'odometer_km_today': round(km, 1),
            'fuel_allowance_inr': fuel,
            'jobs_today': fatigue.get('jobs_assigned_today', 0),
            'fatigue_score': fatigue.get('fatigue_score', 0.0),
            'fatigue_level': fatigue.get('fatigue_level', 'FRESH'),
            'dispatch_allowed': fatigue.get('dispatch_allowed', True),
        })

    gini = workload_fatigue_service.calculate_workforce_gini_inequality(earnings_list)
    return api_success(data={
        'active_units_count': len(fleet_rows),
        'total_distance_km': round(total_km, 1),
        'total_fuel_allowance_inr': round(total_fuel, 2),
        'workforce_gini_inequality': gini,
        'fleet': fleet_rows,
    })
