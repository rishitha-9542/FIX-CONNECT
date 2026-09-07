"""
FIXCONNECT - Technician Search & Recommendation Tests
Verifies proximity queries, match scoring, and multi-factor ranking.
"""

from backend.services.location_service import LocationService
from backend.services.recommendation_service import RecommendationService


def test_nearby_technicians_query(client):
    """Finds active technicians within Vijayawada 15km radius."""
    nearby = LocationService.get_technicians_in_proximity(
        customer_lat=16.5062,
        customer_lon=80.6480,
        radius_km=15.0
    )
    assert len(nearby) >= 3
    # First result should be closest
    assert nearby[0]['distance_km'] <= nearby[-1]['distance_km']
    assert 'eta_minutes' in nearby[0]


def test_multi_factor_recommendations(client):
    """Ranks technicians with transparent score breakdown."""
    ranked = RecommendationService.rank_technicians(
        customer_lat=16.5062,
        customer_lon=80.6480,
        device_category='Washing Machine',
        radius_km=15.0,
        sort_by='best_match'
    )
    assert len(ranked) >= 3
    top_tech = ranked[0]
    assert 'match_score' in top_tech
    assert 'score_breakdown' in top_tech
    assert 0.0 <= top_tech['match_score'] <= 100.0


def test_recommendations_sort_by_rating(client):
    """Sort by rating returns highest rated first."""
    ranked = RecommendationService.rank_technicians(
        customer_lat=16.5062,
        customer_lon=80.6480,
        radius_km=15.0,
        sort_by='rating'
    )
    ratings = [t['rating'] for t in ranked]
    assert ratings == sorted(ratings, reverse=True)
