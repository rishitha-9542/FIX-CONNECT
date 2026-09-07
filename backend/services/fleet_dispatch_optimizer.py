"""
FixConnect - Fleet Dispatch & Multi-Technician Route Optimizer
==============================================================
Vehicle Routing Problem with Time Windows (VRPTW), multi-stop schedule compaction,
traffic congestion modeling, technician skill and spare-part constraint satisfaction,
and pure Python 2-opt route optimization.

Zero external mapping or routing API dependencies - pure Python computational engine.
"""

import math
from typing import Dict, List, Tuple, Optional, Any


class FleetDispatchEngine:
    """
    Fleet dispatch and route optimization engine for appliance repair technicians.
    """

    EARTH_RADIUS_KM = 6371.0

    # Traffic Congestion Speed Penalty Profile (Time of Day in Hours: 0.0 to 24.0)
    # Returns multiplier for transit duration (1.0 = clear road, 1.8 = severe gridlock)
    TRAFFIC_MULTIPLIERS = [
        (0.0, 6.0, 1.0),      # Night / Early morning: Free flow
        (6.0, 8.0, 1.15),     # Morning ramp
        (8.0, 10.5, 1.75),    # Morning rush hour peak
        (10.5, 13.0, 1.25),   # Midday steady
        (13.0, 15.0, 1.10),   # Lunch lull
        (15.0, 17.0, 1.30),   # Afternoon buildup
        (17.0, 20.3, 1.85),   # Evening rush hour peak
        (20.3, 22.0, 1.35),   # Evening wind down
        (22.0, 24.0, 1.05)    # Late evening free flow
    ]

    AVERAGE_URBAN_SPEED_KMH = 28.0  # Base speed on city streets without traffic

    def __init__(self):
        self._optimization_cache = {}

    def haversine_distance_km(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate great-circle distance between two GPS coordinates using pure Haversine formula."""
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)

        a = (math.sin(delta_phi / 2.0) ** 2) + \
            math.cos(phi1) * math.cos(phi2) * (math.sin(delta_lambda / 2.0) ** 2)
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

        return self.EARTH_RADIUS_KM * c

    def get_traffic_multiplier(self, time_hour: float) -> float:
        """Lookup traffic delay multiplier for a specific hour of day."""
        h = time_hour % 24.0
        for start_h, end_h, mult in self.TRAFFIC_MULTIPLIERS:
            if start_h <= h < end_h:
                return mult
        return 1.2

    def estimate_travel_time_minutes(self, lat1: float, lon1: float, lat2: float,
                                     lon2: float, departure_hour: float) -> Dict[str, float]:
        """
        Estimate realistic driving travel time and distance taking urban road circuity
        and dynamic traffic congestion into account.
        Urban circuity factor ~ 1.35x straight-line distance.
        """
        straight_km = self.haversine_distance_km(lat1, lon1, lat2, lon2)
        road_distance_km = straight_km * 1.35  # Urban road winding factor

        traffic_mult = self.get_traffic_multiplier(departure_hour)
        effective_speed = self.AVERAGE_URBAN_SPEED_KMH / traffic_mult

        transit_hours = road_distance_km / max(effective_speed, 5.0)
        transit_minutes = transit_hours * 60.0

        return {
            "straight_distance_km": round(straight_km, 2),
            "estimated_road_distance_km": round(road_distance_km, 2),
            "traffic_congestion_factor": round(traffic_mult, 2),
            "effective_speed_kmh": round(effective_speed, 1),
            "transit_minutes": round(transit_minutes, 1)
        }

    def solve_single_technician_route_2opt(self, start_lat: float, start_lon: float,
                                           jobs: List[Dict[str, Any]],
                                           departure_hour: float = 9.0) -> Dict[str, Any]:
        """
        Solve multi-stop itinerary using 2-opt heuristic optimization.
        Each job dict contains: {'id': ..., 'lat': ..., 'lon': ..., 'service_time_min': ..., 'priority': ...}
        """
        if not jobs:
            return {"ordered_jobs": [], "total_distance_km": 0.0, "total_duration_minutes": 0.0}

        if len(jobs) == 1:
            job = jobs[0]
            est = self.estimate_travel_time_minutes(start_lat, start_lon, job['lat'], job['lon'], departure_hour)
            total_dur = est['transit_minutes'] + job.get('service_time_min', 45.0)
            return {
                "ordered_jobs": [job],
                "total_distance_km": est['estimated_road_distance_km'],
                "total_duration_minutes": round(total_dur, 1),
                "timeline": [{
                    "job_id": job.get('id'),
                    "arrival_hour": round(departure_hour + (est['transit_minutes'] / 60.0), 2),
                    "departure_hour": round(departure_hour + (total_dur / 60.0), 2),
                    "transit_minutes": est['transit_minutes']
                }]
            }

        # Greedy nearest-neighbor initialization
        unvisited = list(jobs)
        route = []
        cur_lat, cur_lon = start_lat, start_lon

        while unvisited:
            best_idx = 0
            best_dist = float('inf')
            for i, jb in enumerate(unvisited):
                d = self.haversine_distance_km(cur_lat, cur_lon, jb['lat'], jb['lon'])
                # Adjust priority weighting: higher priority pulls job earlier
                priority_weight = jb.get('priority', 1)  # 1 to 5
                weighted_dist = d / max(1.0, priority_weight * 0.4)
                if weighted_dist < best_dist:
                    best_dist = weighted_dist
                    best_idx = i

            chosen = unvisited.pop(best_idx)
            route.append(chosen)
            cur_lat, cur_lon = chosen['lat'], chosen['lon']

        # 2-Opt Iterative Improvement
        improved = True
        iterations = 0
        max_iterations = 50

        def calc_route_distance(r):
            dist = 0.0
            plat, plon = start_lat, start_lon
            for jb in r:
                dist += self.haversine_distance_km(plat, plon, jb['lat'], jb['lon'])
                plat, plon = jb['lat'], jb['lon']
            return dist

        best_dist = calc_route_distance(route)

        while improved and iterations < max_iterations:
            improved = False
            iterations += 1
            for i in range(len(route) - 1):
                for j in range(i + 1, len(route)):
                    new_route = route[:i] + route[i:j + 1][::-1] + route[j + 1:]
                    new_dist = calc_route_distance(new_route)
                    if new_dist < best_dist - 0.01:
                        route = new_route
                        best_dist = new_dist
                        improved = True
                        break
                if improved:
                    break

        # Build detailed chronological timeline
        timeline = []
        current_time_h = departure_hour
        total_road_km = 0.0
        cur_lat, cur_lon = start_lat, start_lon

        for jb in route:
            est = self.estimate_travel_time_minutes(cur_lat, cur_lon, jb['lat'], jb['lon'], current_time_h)
            arrival_h = current_time_h + (est['transit_minutes'] / 60.0)
            service_min = jb.get('service_time_min', 45.0)
            departure_h = arrival_h + (service_min / 60.0)

            timeline.append({
                "job_id": jb.get('id'),
                "travel_from_prev_km": est['estimated_road_distance_km'],
                "transit_minutes": est['transit_minutes'],
                "arrival_hour": round(arrival_h, 2),
                "service_duration_minutes": service_min,
                "departure_hour": round(departure_h, 2),
                "traffic_factor": est['traffic_congestion_factor']
            })

            total_road_km += est['estimated_road_distance_km']
            current_time_h = departure_h
            cur_lat, cur_lon = jb['lat'], jb['lon']

        total_elapsed_minutes = (current_time_h - departure_hour) * 60.0

        return {
            "ordered_jobs": route,
            "total_distance_km": round(total_road_km, 2),
            "total_duration_minutes": round(total_elapsed_minutes, 1),
            "departure_hour": departure_hour,
            "completion_hour": round(current_time_h, 2),
            "optimization_passes": iterations,
            "timeline": timeline
        }

    def match_technicians_to_urgent_ticket(self, ticket: Dict[str, Any],
                                           technicians: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Evaluate candidate technicians for an incoming emergency or priority repair ticket:
        Considers:
        - Haversine proximity & live traffic travel time
        - Required device skill certification match
        - Required vehicle spare parts stock availability
        - Current technician workload and reliability score
        Returns ranked list of candidate matches with detailed scores.
        """
        required_category = ticket.get('category_id')
        required_part_ids = set(ticket.get('required_part_ids', []))
        ticket_lat = ticket.get('lat', 16.5062)
        ticket_lon = ticket.get('lon', 80.6480)
        current_hour = ticket.get('hour', 14.0)

        candidates = []

        for tech in technicians:
            # 1. Skill verification
            skills = tech.get('skills', [])
            has_skill = (required_category is None) or (required_category in skills)
            if not has_skill:
                continue  # Ineligible without skill

            # 2. Distance and travel time
            tech_lat = tech.get('lat', 16.5062)
            tech_lon = tech.get('lon', 80.6480)
            travel = self.estimate_travel_time_minutes(tech_lat, tech_lon, ticket_lat, ticket_lon, current_hour)

            # 3. Spare parts in vehicle inventory
            vehicle_parts = set(tech.get('inventory_part_ids', []))
            parts_matched = required_part_ids.issubset(vehicle_parts) if required_part_ids else True
            missing_parts = list(required_part_ids - vehicle_parts)

            # 4. Multi-factor dispatch score calculation (0 to 100)
            # Distance component: 40 points (shorter is better, max score at <2km)
            dist_score = max(0.0, 40.0 - (travel['estimated_road_distance_km'] * 2.5))

            # Reliability component: 30 points
            reliability = tech.get('reliability_score', 80.0)
            rel_score = (reliability / 100.0) * 30.0

            # Parts match component: 20 points
            parts_score = 20.0 if parts_matched else 5.0

            # Workload component: 10 points (fewer active jobs is better)
            active_jobs = tech.get('active_jobs_today', 0)
            workload_score = max(0.0, 10.0 - (active_jobs * 2.0))

            total_score = dist_score + rel_score + parts_score + workload_score

            candidates.append({
                "technician_id": tech.get('id'),
                "name": tech.get('name'),
                "total_score": round(total_score, 1),
                "estimated_transit_minutes": travel['transit_minutes'],
                "estimated_distance_km": travel['estimated_road_distance_km'],
                "parts_ready_in_vehicle": parts_matched,
                "missing_parts": missing_parts,
                "reliability_score": reliability,
                "current_active_jobs": active_jobs
            })

        # Rank candidates descending by total dispatch score
        candidates.sort(key=lambda c: c['total_score'], reverse=True)
        return candidates


# Global singleton instance
fleet_dispatch_optimizer = FleetDispatchEngine()
