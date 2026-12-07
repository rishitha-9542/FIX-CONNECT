"""
Unit tests for Domain 32 VRP 2-Opt solver, Haversine legs, emergency insertion, and validators.
"""

import pytest

from backend.domains.route_optimization.vrp_solver_engine import (
    compute_leg_schedule,
    evaluate_best_insertion,
    haversine_km,
    solve_nearest_neighbor_and_2opt,
)
from backend.domains.route_optimization.validators import (
    RouteValidationError,
    validate_coordinates,
    validate_mileage_payload,
)


def test_haversine_and_2opt_route_optimization():
    depot = (16.5062, 80.6480)
    stops = [
        {'id': 1, 'latitude': 16.5400, 'longitude': 80.6700, 'service_duration_min': 45},
        {'id': 2, 'latitude': 16.5100, 'longitude': 80.6500, 'service_duration_min': 45},
        {'id': 3, 'latitude': 16.5250, 'longitude': 80.6600, 'service_duration_min': 45},
        {'id': 4, 'latitude': 16.5080, 'longitude': 80.6490, 'service_duration_min': 45},
    ]
    assert haversine_km(*depot, stops[1]['latitude'], stops[1]['longitude']) > 0
    ordered = solve_nearest_neighbor_and_2opt(depot, stops)
    assert len(ordered) == 4
    assert ordered[0]['id'] == 4

    annotated, summary = compute_leg_schedule(depot, ordered, 'EVENING')
    assert len(annotated) == 4
    assert summary['total_distance_km'] > 0
    assert summary['fuel_budget_inr'] > 0
    assert annotated[0]['planned_eta'].startswith('17:')


def test_emergency_insertion_evaluator():
    depot = (16.5062, 80.6480)
    by_tech = {
        1: [{'latitude': 16.5100, 'longitude': 80.6500}, {'latitude': 16.5200, 'longitude': 80.6600}],
        2: [{'latitude': 16.5800, 'longitude': 80.7200}],
    }
    best = evaluate_best_insertion(depot, by_tech, 16.5150, 80.6550, 'MORNING')
    assert best['recommended_technician_id'] == 1
    assert best['marginal_detour_km'] >= 0.0


def test_route_validators():
    lat, lon = validate_coordinates(16.5062, 80.6480)
    assert lat == 16.5062 and lon == 80.6480

    with pytest.raises(RouteValidationError):
        validate_coordinates(55.0, -3.0)

    with pytest.raises(RouteValidationError):
        validate_mileage_payload({'technician_id': 1, 'odometer_start_km': 100.0, 'odometer_end_km': 95.0})
