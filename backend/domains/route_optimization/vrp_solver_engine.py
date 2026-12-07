"""
FIXCONNECT - Multi-Stop VRP 2-Opt Tour Optimizer, Traffic Matrix & Fuel/CO2 Engine
"""

import math


EARTH_RADIUS_KM = 6371.0
FUEL_RATE_INR_PER_KM = 3.75
CO2_KG_PER_KM_TWOWHEELER = 0.042

TRAFFIC_MULTIPLIER_BY_SHIFT = {
    'MORNING': 1.18,
    'AFTERNOON': 1.28,
    'EVENING': 1.42,
    'FULL_DAY': 1.25,
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return round(2.0 * EARTH_RADIUS_KM * math.atan2(math.sqrt(a), math.sqrt(1.0 - a)), 3)


def compute_tour_distance(depot: tuple[float, float], ordered_stops: list[dict]) -> float:
    if not ordered_stops:
        return 0.0
    total = 0.0
    cur_lat, cur_lon = depot
    for st in ordered_stops:
        total += haversine_km(cur_lat, cur_lon, st['latitude'], st['longitude'])
        cur_lat, cur_lon = st['latitude'], st['longitude']
    return round(total, 2)


def solve_nearest_neighbor_and_2opt(depot: tuple[float, float], stops: list[dict]) -> list[dict]:
    """Builds nearest-neighbor seed route and eliminates crossings with 2-opt swaps."""
    if len(stops) <= 2:
        return list(stops)

    remaining = list(stops)
    ordered = []
    cur_lat, cur_lon = depot
    while remaining:
        best_idx = min(
            range(len(remaining)),
            key=lambda i: haversine_km(cur_lat, cur_lon, remaining[i]['latitude'], remaining[i]['longitude']),
        )
        chosen = remaining.pop(best_idx)
        ordered.append(chosen)
        cur_lat, cur_lon = chosen['latitude'], chosen['longitude']

    improved = True
    while improved and len(ordered) >= 4:
        improved = False
        best_dist = compute_tour_distance(depot, ordered)
        for i in range(len(ordered) - 1):
            for j in range(i + 2, len(ordered)):
                candidate = ordered[:i] + list(reversed(ordered[i:j])) + ordered[j:]
                cand_dist = compute_tour_distance(depot, candidate)
                if cand_dist + 0.02 < best_dist:
                    ordered = candidate
                    best_dist = cand_dist
                    improved = True
                    break
            if improved:
                break
    return ordered


def compute_leg_schedule(
    depot: tuple[float, float],
    ordered_stops: list[dict],
    shift_window: str = 'MORNING',
) -> tuple[list[dict], dict]:
    mult = TRAFFIC_MULTIPLIER_BY_SHIFT.get(shift_window, 1.25)
    start_hour = {'MORNING': 9, 'AFTERNOON': 13, 'EVENING': 17, 'FULL_DAY': 9}.get(shift_window, 9)
    elapsed_min = start_hour * 60.0

    cur_lat, cur_lon = depot
    total_km = 0.0
    total_drive_min = 0.0
    annotated = []

    for seq, stop in enumerate(ordered_stops, start=1):
        dist = haversine_km(cur_lat, cur_lon, stop['latitude'], stop['longitude'])
        drive_min = round((dist / 26.0) * 60.0 * mult, 1)
        elapsed_min += drive_min
        eta_h = int(elapsed_min // 60) % 24
        eta_m = int(elapsed_min % 60)

        entry = dict(stop)
        entry['stop_sequence'] = seq
        entry['leg_distance_km'] = round(dist, 2)
        entry['leg_drive_min'] = drive_min
        entry['planned_eta'] = f"{eta_h:02d}:{eta_m:02d}"
        annotated.append(entry)

        total_km += dist
        total_drive_min += drive_min
        elapsed_min += int(stop.get('service_duration_min', 45))
        cur_lat, cur_lon = stop['latitude'], stop['longitude']

    summary = {
        'total_distance_km': round(total_km, 2),
        'estimated_drive_min': round(total_drive_min, 1),
        'fuel_budget_inr': round(total_km * FUEL_RATE_INR_PER_KM, 2),
        'co2_kg_estimate': round(total_km * CO2_KG_PER_KM_TWOWHEELER, 3),
    }
    return annotated, summary


def evaluate_best_insertion(
    depot: tuple[float, float],
    stops_by_tech: dict[int, list[dict]],
    new_lat: float,
    new_lon: float,
    shift_window: str = 'MORNING',
) -> dict:
    """Evaluates marginal detour cost for inserting an emergency booking into each technician tour."""
    mult = TRAFFIC_MULTIPLIER_BY_SHIFT.get(shift_window, 1.25)
    best = None

    for tech_id, tech_stops in stops_by_tech.items():
        base_km = compute_tour_distance(depot, tech_stops)
        for pos in range(len(tech_stops) + 1):
            candidate = (
                tech_stops[:pos]
                + [{'latitude': new_lat, 'longitude': new_lon}]
                + tech_stops[pos:]
            )
            detour_km = round(max(0.0, compute_tour_distance(depot, candidate) - base_km), 2)
            delay_min = round((detour_km / 26.0) * 60.0 * mult, 1)
            if best is None or detour_km < best['marginal_detour_km']:
                best = {
                    'recommended_technician_id': tech_id,
                    'insert_at_sequence': pos + 1,
                    'marginal_detour_km': detour_km,
                    'marginal_delay_min': delay_min,
                }
    return best
