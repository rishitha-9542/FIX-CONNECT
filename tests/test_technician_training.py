"""
FixConnect - Technician Training Academy & Certification Test Suite
Tests training curriculum evaluation, assessment quiz scoring,
and digital certification & badge issuance.
"""

import pytest
from backend.services.technician_training_academy_service import (
    TechnicianTrainingAcademyService,
    technician_training_service
)


class TestTechnicianTrainingAcademyService:

    @pytest.fixture
    def service(self):
        return TechnicianTrainingAcademyService()

    def test_submit_module_assessment_passed(self, service):
        # Module HVAC_02: Both answers correct (index 1 for Q1 and Q2)
        answers = {"Q1": 1, "Q2": 1}
        res = service.submit_module_assessment(
            technician_id=101,
            module_code="MOD_HVAC_02",
            user_answers=answers
        )
        assert res["success"] is True
        assessment = res["assessment"]
        assert assessment["score_achieved_pct"] == 100.0
        assert assessment["passed"] is True
        assert assessment["badge_awarded"] == "Certified R32 Gas Specialist"
        assert "CERT-VJA" in assessment["certificate_id"]

    def test_submit_module_assessment_failed(self, service):
        # Both answers wrong
        answers = {"Q1": 0, "Q2": 0}
        res = service.submit_module_assessment(
            technician_id=102,
            module_code="MOD_HVAC_02",
            user_answers=answers
        )
        assert res["success"] is True
        assessment = res["assessment"]
        assert assessment["score_achieved_pct"] == 0.0
        assert assessment["passed"] is False
        assert assessment["badge_awarded"] is None

    def test_get_technician_badges(self, service):
        service.submit_module_assessment(103, "MOD_HVAC_02", {"Q1": 1, "Q2": 1})
        badges = service.get_technician_badges(103)
        assert "Certified R32 Gas Specialist" in badges
