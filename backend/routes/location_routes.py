"""
FIXCONNECT - Location Utilities Routes (/api/locations)
Provides pure Python distance computation and coverage service areas.
"""

from flask import Blueprint, request
from backend.services.location_service import LocationService
from backend.models import ServiceArea
from backend.utils.response import api_success, api_error

location_bp = Blueprint('locations', __name__, url_prefix='/api/locations')


@location_bp.route('/distance', methods=['GET'])
def get_distance():
    try:
        lat1 = float(request.args.get('lat1'))
        lon1 = float(request.args.get('lon1'))
        lat2 = float(request.args.get('lat2'))
        lon2 = float(request.args.get('lon2'))
    except (TypeError, ValueError):
        return api_error("Requires numeric query params: lat1, lon1, lat2, lon2", status_code=400)

    result = LocationService.compute_distance_between(lat1, lon1, lat2, lon2)
    return api_success(data=result)


@location_bp.route('/service-areas', methods=['GET'])
def get_service_areas():
    areas = ServiceArea.query.all()
    unique_areas = {}
    for a in areas:
        if a.area_name not in unique_areas:
            unique_areas[a.area_name] = {
                'area_name': a.area_name,
                'pincode': a.pincode,
                'city': a.city
            }
    return api_success(data=list(unique_areas.values()))
