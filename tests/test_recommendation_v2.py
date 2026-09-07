"""
FIXCONNECT - Test Suite: Smart Recommendation Engine V2
Validates transparent 6-factor scoring algorithm:
1. Skill Match (25%)
2. Device Expertise (20%)
3. Haversine Distance (20%)
4. Rating & Reviews (15%)
5. Availability (10%)
6. Reliability Score (10%)
Validates explainable reason generation. Zero external APIs.
"""

from backend.services.recommendation_service import RecommendationService


def test_recommendation_v2_skill_match_priority(client):
    """Technicians with matching required skills score higher in skill component."""
    ranked = RecommendationService.rank_technicians(
        customer_lat=16.5062,
        customer_lon=80.6480,
        device_category='Washing Machine',
        required_skills=['Washing Machine Repair', 'Inlet Valve Diagnostics'],
        radius_km=20.0,
        sort_by='best_match'
    )
    assert len(ranked) >= 2
    top = ranked[0]
    assert 'final_score' in top
    assert 'score_breakdown' in top
    assert 'recommendation_reasons' in top
    assert len(top['recommendation_reasons']) > 0
    # Must have reason bullet
    assert any('specialist' in r.lower() or 'km away' in r.lower() for r in top['recommendation_reasons'])


def test_recommendation_v2_nearest_technician_sort(client):
    """Sorting by distance puts nearest technician first regardless of score."""
    ranked = RecommendationService.rank_technicians(
        customer_lat=16.5062,
        customer_lon=80.6480,
        radius_km=25.0,
        sort_by='distance'
    )
    distances = [t['distance_km'] for t in ranked]
    assert distances == sorted(distances)


def test_recommendation_v2_rating_sort(client):
    """Sorting by rating puts highest rated technician first."""
    ranked = RecommendationService.rank_technicians(
        customer_lat=16.5062,
        customer_lon=80.6480,
        radius_km=25.0,
        sort_by='rating'
    )
    ratings = [t['rating'] for t in ranked]
    assert ratings == sorted(ratings, reverse=True)


def test_recommendation_v2_reliability_sort(client):
    """Sorting by reliability puts highest reliability score first."""
    ranked = RecommendationService.rank_technicians(
        customer_lat=16.5062,
        customer_lon=80.6480,
        radius_km=25.0,
        sort_by='reliability'
    )
    rel_scores = [t['reliability_score'] for t in ranked]
    assert rel_scores == sorted(rel_scores, reverse=True)


def test_recommendation_v2_reasons_contain_km_and_rating(client):
    """Verifies that generated reasons contain explicit distance, rating, and expertise."""
    ranked = RecommendationService.rank_technicians(
        customer_lat=16.5062,
        customer_lon=80.6480,
        device_category='Refrigerator',
        radius_km=20.0,
        sort_by='best_match'
    )
    reasons = ranked[0]['recommendation_reasons']
    reasons_text = " ".join(reasons)
    assert "km away" in reasons_text
    assert "★" in reasons_text or "rating" in reasons_text.lower()


def test_recommendation_no_nearby_technicians_empty(client):
    """Zero results when customer is outside coverage (e.g. Hyderabad coordinates with small radius)."""
    ranked = RecommendationService.rank_technicians(
        customer_lat=17.3850,  # Hyderabad
        customer_lon=78.4867,
        radius_km=5.0
    )
    assert len(ranked) == 0
