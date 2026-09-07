"""
FIXCONNECT - Location & Proximity Service
Uses pure Python Haversine formula to compute technician distances.
ZERO external map APIs.
"""

from backend.models import Technician, ServiceArea
from backend.utils.haversine import haversine_distance, calculate_estimated_travel_time


class LocationService:

    @staticmethod
    def get_technicians_in_proximity(customer_lat: float, customer_lon: float, radius_km: float = 15.0, category: str = None, available_only: bool = False):
        """
        Finds all active technicians within specified radius using the Haversine formula.
        Attaches calculated distance in kilometers and estimated travel time in minutes.
        """
        query = Technician.query.filter(Technician.status == 'ACTIVE')

        if available_only:
            query = query.filter(Technician.availability == 'AVAILABLE')

        technicians = query.all()
        results = []

        for tech in technicians:
            tech_lat = float(tech.latitude)
            tech_lon = float(tech.longitude)

            distance = haversine_distance(customer_lat, customer_lon, tech_lat, tech_lon)

            # Filter by radius
            if distance <= radius_km:
                eta_minutes = calculate_estimated_travel_time(distance)
                tech_data = tech.to_dict()
                tech_data['distance_km'] = distance
                tech_data['eta_minutes'] = eta_minutes

                # Get technician coverage areas
                coverage_areas = [sa.area_name for sa in tech.service_areas]
                tech_data['coverage_areas'] = coverage_areas

                results.append(tech_data)

        # Sort primarily by proximity
        results.sort(key=lambda x: x['distance_km'])
        return results

    @staticmethod
    def compute_distance_between(lat1: float, lon1: float, lat2: float, lon2: float) -> dict:
        """Returns distance and transit ETA between any two coordinates."""
        distance = haversine_distance(lat1, lon1, lat2, lon2)
        eta = calculate_estimated_travel_time(distance)
        return {
            'distance_km': distance,
            'eta_minutes': eta
        }
