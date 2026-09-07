"""
FixConnect - Lead Urgency, Customer Lifetime Value (LTV) & Technician Matching Service
Provides predictive triage scoring, First-Time-Fix-Rate (FTFR) technician matching,
ward dispatch density weighting, and VIP loyalty categorization for Andhra Pradesh.
"""

from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Optional, Tuple


class LeadScoringService:
    """
    Enterprise lead scoring and automated dispatch routing prioritization.
    Prioritizes leads based on emergency severity, customer value, technician
    brand mastery, and Vijayawada municipal ward density.
    """

    # High-density and commercial hub wards in Vijayawada
    COMMERCIAL_AND_HIGH_DENSITY_WARDS = {
        "WARD_07": {"name": "Governorpet Commercial Hub", "density_mult": 1.35},
        "WARD_08": {"name": "Besant Road Retail Corridor", "density_mult": 1.40},
        "WARD_12": {"name": "Suryaraopet Medical & Residential", "density_mult": 1.25},
        "WARD_18": {"name": "Benz Circle Tech Corridor", "density_mult": 1.50},
        "WARD_28": {"name": "Auto Nagar Industrial & Logistics", "density_mult": 1.45},
        "WARD_32": {"name": "Bhavanipuram Residential", "density_mult": 1.15}
    }

    # Urgency weights based on appliance type and reported symptom
    APPLIANCE_URGENCY_BASE = {
        "REFRIGERATOR": 85,      # Food spoilage, perishable medicines (insulin)
        "RO_PURIFIER": 80,       # Potable drinking water safety
        "AIR_CONDITIONER": 75,   # Extreme Vijayawada summer heat (May-June 44°C)
        "WASHING_MACHINE": 55,   # Laundry backup
        "MICROWAVE": 50,         # Cooking alternative available
        "TELEVISION": 40         # Entertainment non-critical
    }

    SYMPTOM_SEVERITY_MULTIPLIERS = {
        "BURNING_SMELL": 2.0,
        "SPARKING": 2.0,
        "WATER_LEAKING": 1.7,
        "FOOD_SPOILING": 1.6,
        "COMPLETE_DEAD": 1.4,
        "STRANGE_NOISE": 1.2,
        "COOLING_LOW": 1.3,
        "GENERAL_SERVICE": 1.0
    }

    def __init__(self):
        self.dispatch_log: List[Dict[str, Any]] = []

    def calculate_urgency_score(self, appliance_type: str, symptom_code: str, is_senior_citizen: bool = False) -> Dict[str, Any]:
        """
        Calculates normalized urgency score (1-100) and SLA response window.
        """
        app_upper = appliance_type.upper().strip()
        sym_upper = symptom_code.upper().strip()

        base = self.APPLIANCE_URGENCY_BASE.get(app_upper, 50)
        mult = self.SYMPTOM_SEVERITY_MULTIPLIERS.get(sym_upper, 1.0)
        
        raw_score = base * mult
        if is_senior_citizen:
            raw_score += 15.0  # Senior citizen priority concession

        score = min(100.0, round(raw_score, 1))

        if score >= 90:
            tier = "P0_IMMEDIATE_EMERGENCY"
            sla_target_minutes = 30
        elif score >= 75:
            tier = "P1_HIGH_PRIORITY"
            sla_target_minutes = 60
        elif score >= 55:
            tier = "P2_STANDARD_SERVICE"
            sla_target_minutes = 180
        else:
            tier = "P3_FLEXIBLE_ROUTINE"
            sla_target_minutes = 360

        return {
            "urgency_score": score,
            "priority_tier": tier,
            "target_sla_minutes": sla_target_minutes,
            "appliance": app_upper,
            "symptom": sym_upper
        }

    def compute_customer_ltv_tier(
        self,
        total_completed_bookings: int,
        total_spend_inr: float,
        account_age_months: int,
        avg_rating_given: float
    ) -> Dict[str, Any]:
        """
        Evaluates Customer Lifetime Value (LTV) tier and retention priority.
        """
        # Weighted LTV formula
        spend_factor = min(50.0, total_spend_inr / 500.0)
        booking_factor = min(30.0, total_completed_bookings * 6.0)
        loyalty_factor = min(20.0, account_age_months * 1.5)

        ltv_score = round(spend_factor + booking_factor + loyalty_factor, 1)

        if ltv_score >= 80 or total_spend_inr >= 15000:
            tier = "DIAMOND_VIP"
            discount_pct = 10.0
            dedicated_account_mgr = True
        elif ltv_score >= 55 or total_spend_inr >= 8000:
            tier = "GOLD_PREMIUM"
            discount_pct = 5.0
            dedicated_account_mgr = False
        elif ltv_score >= 30:
            tier = "SILVER_REGULAR"
            discount_pct = 0.0
            dedicated_account_mgr = False
        else:
            tier = "BRONZE_NEW"
            discount_pct = 0.0
            dedicated_account_mgr = False

        return {
            "ltv_score": ltv_score,
            "tier": tier,
            "discount_percentage": discount_pct,
            "dedicated_account_manager": dedicated_account_mgr,
            "total_spend": total_spend_inr,
            "completed_bookings": total_completed_bookings
        }

    def match_technicians_by_brand_and_ftfr(
        self,
        appliance_type: str,
        brand_name: str,
        ward_id: str,
        candidate_technicians: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Ranks technicians by composite compatibility:
        - Brand mastery (FTFR on this specific brand): 40%
        - Ward proximity / geofence containment: 30%
        - Overall customer satisfaction rating: 20%
        - Current queue workload (fewer active jobs = higher score): 10%
        """
        ranked = []
        brand_clean = brand_name.upper().strip()
        app_clean = appliance_type.upper().strip()

        for tech in candidate_technicians:
            # 1. Brand FTFR
            brand_ftfr = tech.get("brand_ftfr", {}).get(brand_clean, 0.75)  # default 75%
            score_brand = brand_ftfr * 40.0

            # 2. Ward proximity
            tech_ward = tech.get("primary_ward", "")
            is_same_ward = (tech_ward.upper() == ward_id.upper())
            score_ward = 30.0 if is_same_ward else 18.0

            # 3. Overall rating (normalized from 5.0 scale)
            rating = tech.get("rating", 4.5)
            score_rating = (min(5.0, max(1.0, rating)) / 5.0) * 20.0

            # 4. Active queue load
            active_jobs = tech.get("active_jobs", 0)
            score_queue = max(0.0, 10.0 - (active_jobs * 2.5))

            composite = round(score_brand + score_ward + score_rating + score_queue, 1)

            ranked.append({
                "technician_id": tech.get("id"),
                "name": tech.get("name"),
                "phone": tech.get("phone"),
                "compatibility_score": composite,
                "brand_ftfr_percent": round(brand_ftfr * 100, 1),
                "is_same_ward": is_same_ward,
                "rating": rating,
                "active_jobs": active_jobs
            })

        # Sort descending by composite compatibility score
        ranked.sort(key=lambda x: x["compatibility_score"], reverse=True)
        return ranked

    def generate_dispatch_triage_decision(
        self,
        lead_id: str,
        customer_name: str,
        appliance_type: str,
        brand_name: str,
        symptom_code: str,
        ward_id: str,
        candidate_technicians: List[Dict[str, Any]],
        is_senior_citizen: bool = False,
        customer_spend: float = 0.0
    ) -> Dict[str, Any]:
        """
        End-to-end dispatch triage engine.
        Synthesizes urgency, LTV, ward multipliers, and best technician match.
        """
        urgency = self.calculate_urgency_score(appliance_type, symptom_code, is_senior_citizen)
        ltv = self.compute_customer_ltv_tier(
            total_completed_bookings=1 if customer_spend > 0 else 0,
            total_spend_inr=customer_spend,
            account_age_months=3,
            avg_rating_given=5.0
        )
        ranked_techs = self.match_technicians_by_brand_and_ftfr(
            appliance_type, brand_name, ward_id, candidate_technicians
        )

        ward_info = self.COMMERCIAL_AND_HIGH_DENSITY_WARDS.get(
            ward_id.upper(), {"name": f"Ward {ward_id}", "density_mult": 1.0}
        )

        top_tech = ranked_techs[0] if ranked_techs else None

        decision = {
            "lead_id": lead_id,
            "customer_name": customer_name,
            "ward_name": ward_info["name"],
            "urgency": urgency,
            "ltv": ltv,
            "recommended_technician": top_tech,
            "backup_technicians": ranked_techs[1:3] if len(ranked_techs) > 1 else [],
            "automated_dispatch_authorized": bool(top_tech and urgency["urgency_score"] >= 75),
            "generated_at": datetime.now().isoformat()
        }

        self.dispatch_log.append(decision)
        return decision


# Global singleton instance
lead_scoring_service = LeadScoringService()
