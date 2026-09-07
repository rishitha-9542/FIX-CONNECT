"""
FixConnect - Quality Assurance & Technician Skill Matrix Test Suite
Tests mandatory 5-point QA checklists, First-Time-Fix-Rate (FTFR) evaluation,
and technician career progression from Apprentice to Master Engineer.
"""

import pytest
from backend.services.quality_assurance_service import (
    QualityAssuranceService,
    quality_assurance_service
)


class TestQualityAssuranceService:

    @pytest.fixture
    def service(self):
        return QualityAssuranceService()

    def test_audit_post_repair_checklist_all_passed(self, service):
        responses = {
            "AC_Q1": True,
            "AC_Q2": True,
            "AC_Q3": True,
            "AC_Q4": True,
            "AC_Q5": True
        }
        res = service.audit_post_repair_checklist(
            booking_id=9001,
            technician_id=101,
            appliance_type="AIR_CONDITIONER",
            checklist_responses=responses,
            measured_delta_t=11.5,
            measured_amps=6.2
        )
        assert res["passed"] is True
        assert res["compliance_score_percent"] == 100.0
        assert len(res["failed_checks"]) == 0

    def test_audit_post_repair_checklist_mandatory_failed(self, service):
        # Missed Delta T check
        responses = {
            "AC_Q1": True,
            "AC_Q2": False,  # Failed mandatory Delta T
            "AC_Q3": True,
            "AC_Q4": True,
            "AC_Q5": True
        }
        res = service.audit_post_repair_checklist(
            booking_id=9002,
            technician_id=102,
            appliance_type="AIR_CONDITIONER",
            checklist_responses=responses
        )
        assert res["passed"] is False
        assert len(res["failed_checks"]) == 1
        assert "Delta T" in res["failed_checks"][0]

    def test_evaluate_technician_skill_tier_master_engineer(self, service):
        res = service.evaluate_technician_skill_tier(
            technician_id=101,
            total_completed_jobs=520,
            first_time_fix_rate=0.98,
            repeat_defects_count=0
        )
        assert res["current_tier"] == "MASTER_ENGINEER"
        assert res["eligible_for_master_bonus"] is True
        assert res["retraining_required"] is False

    def test_evaluate_technician_skill_tier_retraining_triggered(self, service):
        res = service.evaluate_technician_skill_tier(
            technician_id=105,
            total_completed_jobs=35,
            first_time_fix_rate=0.81,  # Below 85% threshold
            repeat_defects_count=4    # >= 3 defects
        )
        assert res["retraining_required"] is True
