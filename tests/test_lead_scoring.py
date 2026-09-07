"""
FixConnect - Lead Scoring, Customer LTV & Technician Matching Test Suite
Tests urgency triage, senior citizen priority, customer LTV tiers,
and brand-specific FTFR technician matching.
"""

import pytest
from backend.services.lead_scoring_service import (
    LeadScoringService,
    lead_scoring_service
)


class TestLeadScoringService:

    @pytest.fixture
    def service(self):
        return LeadScoringService()

    def test_calculate_urgency_score_refrigerator_spoilage(self, service):
        res = service.calculate_urgency_score("REFRIGERATOR", "FOOD_SPOILING")
        # Base 85 * 1.6 = 136 -> capped at 100
        assert res["urgency_score"] == 100.0
        assert res["priority_tier"] == "P0_IMMEDIATE_EMERGENCY"
        assert res["target_sla_minutes"] == 30

    def test_calculate_urgency_score_senior_citizen(self, service):
        res_normal = service.calculate_urgency_score("AIR_CONDITIONER", "GENERAL_SERVICE", is_senior_citizen=False)
        res_senior = service.calculate_urgency_score("AIR_CONDITIONER", "GENERAL_SERVICE", is_senior_citizen=True)

        assert res_senior["urgency_score"] == res_normal["urgency_score"] + 15.0

    def test_compute_customer_ltv_tier_diamond(self, service):
        res = service.compute_customer_ltv_tier(
            total_completed_bookings=12,
            total_spend_inr=18500.0,
            account_age_months=18,
            avg_rating_given=5.0
        )
        assert res["tier"] == "DIAMOND_VIP"
        assert res["discount_percentage"] == 10.0
        assert res["dedicated_account_manager"] is True

    def test_compute_customer_ltv_tier_bronze(self, service):
        res = service.compute_customer_ltv_tier(
            total_completed_bookings=1,
            total_spend_inr=499.0,
            account_age_months=1,
            avg_rating_given=5.0
        )
        assert res["tier"] == "BRONZE_NEW"
        assert res["discount_percentage"] == 0.0

    def test_match_technicians_by_brand_and_ftfr(self, service):
        candidate_techs = [
            {
                "id": 101,
                "name": "K. Venkat Rao",
                "phone": "9848011221",
                "primary_ward": "WARD_18",
                "brand_ftfr": {"DAIKIN": 0.98, "LG": 0.88},
                "rating": 4.95,
                "active_jobs": 0
            },
            {
                "id": 102,
                "name": "B. Srinivasulu",
                "phone": "9848033443",
                "primary_ward": "WARD_28",
                "brand_ftfr": {"DAIKIN": 0.70, "LG": 0.95},
                "rating": 4.70,
                "active_jobs": 2
            }
        ]

        # In Ward 18 for Daikin AC, Tech 101 should clearly rank first
        ranked = service.match_technicians_by_brand_and_ftfr("AIR_CONDITIONER", "DAIKIN", "WARD_18", candidate_techs)
        assert len(ranked) == 2
        assert ranked[0]["technician_id"] == 101
        assert ranked[0]["is_same_ward"] is True
        assert ranked[0]["compatibility_score"] > ranked[1]["compatibility_score"]

    def test_generate_dispatch_triage_decision(self, service):
        candidate_techs = [
            {
                "id": 101,
                "name": "K. Venkat Rao",
                "phone": "9848011221",
                "primary_ward": "WARD_18",
                "brand_ftfr": {"SAMSUNG": 0.96},
                "rating": 4.95,
                "active_jobs": 0
            }
        ]

        decision = service.generate_dispatch_triage_decision(
            lead_id="LEAD_9901",
            customer_name="Rishi",
            appliance_type="REFRIGERATOR",
            brand_name="SAMSUNG",
            symptom_code="FOOD_SPOILING",
            ward_id="WARD_18",
            candidate_technicians=candidate_techs,
            customer_spend=2500.0
        )

        assert decision["customer_name"] == "Rishi"
        assert decision["urgency"]["priority_tier"] == "P0_IMMEDIATE_EMERGENCY"
        assert decision["recommended_technician"]["technician_id"] == 101
        assert decision["automated_dispatch_authorized"] is True
