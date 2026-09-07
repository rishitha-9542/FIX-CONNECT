"""
FIXCONNECT - Technician Search & Discovery Routes (/api/technicians)
Serves nearby technician discovery via pure Python Haversine formula and multi-factor ranking.
ZERO external map APIs.
"""

from flask import Blueprint, request
from backend.models import Technician
from backend.services.location_service import LocationService
from backend.services.recommendation_service import RecommendationService
from backend.services.review_service import ReviewService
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
