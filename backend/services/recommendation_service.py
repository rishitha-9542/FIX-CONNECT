"""
FIXCONNECT - Smart Recommendation Service V2
Phase 3 Multi-Factor Algorithmic Ranking Engine with AI Diagnostic Skill Integration.
Ranks technicians using transparent 6-factor criteria:
1. AI Required Skill Match (25%)
2. Device Category Expertise (20%)
3. Proximity / Distance via pure Haversine (20%)
4. Rating & Reviews (15%)
5. Availability & Duty Status (10%)
6. Historical Reliability Score (10%)

Outputs transparent bulleted explanation reasons. Zero external APIs.
"""

from typing import List, Dict, Any, Optional
import json
from backend.models import Technician
from backend.models.ai import RecommendationScore
from backend.extensions import db
from backend.services.location_service import LocationService
from backend.utils.haversine import haversine_distance, calculate_travel_eta


class RecommendationService:
    """Smart Recommendation Engine V2 with AI skill matching and explainable scoring."""

    # Explicit 6-factor weights totaling 100.0
    WEIGHT_SKILL_MATCH = 25.0
    WEIGHT_DEVICE_EXPERTISE = 20.0
    WEIGHT_DISTANCE = 20.0
    WEIGHT_RATING = 15.0
    WEIGHT_AVAILABILITY = 10.0
    WEIGHT_RELIABILITY = 10.0

    @classmethod
    def rank_technicians(
        cls,
        customer_lat: float,
        customer_lon: float,
        device_category: Optional[str] = None,
        required_skills: Optional[List[str]] = None,
        problem_description: Optional[str] = None,
        radius_km: float = 25.0,
        sort_by: str = 'best_match',
        customer_id: Optional[int] = None,
        booking_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Computes multi-factor composite recommendation scores and generates explainable reasons.
        Supports sorting by 'best_match', 'distance', 'rating', 'reliability', 'experience'.
        """
        nearby = LocationService.get_technicians_in_proximity(
            customer_lat=customer_lat,
            customer_lon=customer_lon,
            radius_km=radius_km,
            category=device_category
        )

        ranked_list = []
        req_skills_clean = [s.lower().strip() for s in (required_skills or [])]

        for tech in nearby:
            reasons: List[str] = []
            tech_skills = [s.lower().strip() for s in tech.get('skills', [])]
            specialty = tech.get('specialty', '')
            specialty_lower = specialty.lower()

            # -------------------------------------------------------------
            # 1. Skill Match Component (25 pts)
            # -------------------------------------------------------------
            score_skill = 0.0
            if req_skills_clean:
                matched_skills = [
                    s for s in req_skills_clean
                    if any(s in ts or ts in s or any(w in ts for w in s.split() if len(w) > 3) for ts in tech_skills)
                    or s in specialty_lower
                    or (device_category and device_category.lower() in specialty_lower)
                ]
                match_ratio = len(matched_skills) / max(1, len(req_skills_clean))
                base_skill = cls.WEIGHT_SKILL_MATCH * 0.5 if (device_category and device_category.lower() in specialty_lower) else 0.0
                score_skill = max(match_ratio * cls.WEIGHT_SKILL_MATCH, base_skill)
                if matched_skills or score_skill > 0:
                    matched_name = matched_skills[0].title() if matched_skills else f"{device_category} Diagnostics"
                    reasons.append(f"✓ Possesses matching diagnostic skill: '{matched_name}'")
            else:
                score_skill = cls.WEIGHT_SKILL_MATCH * 0.85

            # -------------------------------------------------------------
            # 2. Device Category Expertise Component (20 pts)
            # -------------------------------------------------------------
            score_device = 0.0
            if device_category:
                dev_lower = device_category.lower()
                if dev_lower in specialty_lower or any(dev_lower in s for s in tech_skills):
                    score_device = cls.WEIGHT_DEVICE_EXPERTISE
                    reasons.append(f"✓ {device_category} certified specialist")
                else:
                    score_device = cls.WEIGHT_DEVICE_EXPERTISE * 0.5
            else:
                score_device = cls.WEIGHT_DEVICE_EXPERTISE

            # -------------------------------------------------------------
            # 3. Distance Component via Haversine (20 pts)
            # -------------------------------------------------------------
            dist = float(tech.get('distance_km', 0.0))
            dist_ratio = max(0.0, 1.0 - (dist / radius_km))
            score_distance = dist_ratio * cls.WEIGHT_DISTANCE
            eta_mins = calculate_travel_eta(dist)
            reasons.append(f"✓ {dist:.1f} km away (~{eta_mins} mins travel time)")

            # -------------------------------------------------------------
            # 4. Rating Component (15 pts)
            # -------------------------------------------------------------
            rating = float(tech.get('rating', 4.5))
            score_rating = (min(5.0, max(1.0, rating)) / 5.0) * cls.WEIGHT_RATING
            reviews_count = tech.get('reviews_count', 0)
            if rating >= 4.7:
                reasons.append(f"✓ Top rated {rating:.1f}★ ({reviews_count} customer reviews)")
            else:
                reasons.append(f"✓ {rating:.1f}★ rating ({reviews_count} reviews)")

            # -------------------------------------------------------------
            # 5. Availability & Duty Status Component (10 pts)
            # -------------------------------------------------------------
            avail = tech.get('availability', 'AVAILABLE')
            score_availability = cls.WEIGHT_AVAILABILITY if avail == 'AVAILABLE' else 0.0
            if avail == 'AVAILABLE':
                reasons.append("✓ Available today for immediate doorstep visit")
            else:
                reasons.append("⚠ Currently busy or off-duty")

            # -------------------------------------------------------------
            # 6. Reliability Score Component (10 pts)
            # -------------------------------------------------------------
            rel_score = float(tech.get('reliability_score', 90))
            score_reliability = (min(100.0, max(0.0, rel_score)) / 100.0) * cls.WEIGHT_RELIABILITY
            on_time = tech.get('on_time_rate', 90.0)
            if rel_score >= 90:
                reasons.append(f"✓ Elite reliability ({int(rel_score)}/100, {int(on_time)}% on-time)")
            else:
                reasons.append(f"✓ Reliability score {int(rel_score)}/100")

            # -------------------------------------------------------------
            # Final Composite Score (0.0 to 100.0)
            # -------------------------------------------------------------
            total_score = round(
                score_skill + score_device + score_distance +
                score_rating + score_availability + score_reliability,
                1
            )

            tech_entry = dict(tech)
            tech_entry['match_score'] = total_score
            tech_entry['final_score'] = total_score
            tech_entry['recommendation_reasons'] = reasons[:5]
            tech_entry['explanation_reasons'] = reasons[:5]
            tech_entry['score_breakdown'] = {
                'skill_match': round(score_skill, 1),
                'device_expertise': round(score_device, 1),
                'distance': round(score_distance, 1),
                'rating': round(score_rating, 1),
                'availability': round(score_availability, 1),
                'reliability': round(score_reliability, 1)
            }
            ranked_list.append(tech_entry)

            # Audit record optionally if database session active
            if customer_id or booking_id:
                try:
                    audit = RecommendationScore(
                        booking_id=booking_id,
                        technician_id=tech['id'],
                        customer_id=customer_id,
                        skill_match_score=score_skill,
                        device_expertise_score=score_device,
                        distance_km=dist,
                        distance_score=score_distance,
                        rating_score=score_rating,
                        availability_score=score_availability,
                        reliability_score=score_reliability,
                        final_score=total_score,
                        reasons=json.dumps(reasons)
                    )
                    db.session.add(audit)
                except Exception:
                    pass

        if customer_id or booking_id:
            try:
                db.session.commit()
            except Exception:
                db.session.rollback()

        # Sorting logic
        if sort_by == 'distance':
            ranked_list.sort(key=lambda x: x['distance_km'])
        elif sort_by == 'rating':
            ranked_list.sort(key=lambda x: x['rating'], reverse=True)
        elif sort_by == 'reliability':
            ranked_list.sort(key=lambda x: x['reliability_score'], reverse=True)
        elif sort_by == 'experience':
            ranked_list.sort(key=lambda x: x.get('experience_years', 0), reverse=True)
        else:  # 'best_match'
            ranked_list.sort(key=lambda x: x['match_score'], reverse=True)

        return ranked_list
