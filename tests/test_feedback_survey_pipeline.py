"""
FixConnect - Customer Feedback Survey Pipeline Test Suite
Tests survey dispatch invitation generation, customer response ingestion,
and automated escalation triggering for low ratings (NPS <= 5).
"""

import pytest
from backend.services.customer_feedback_survey_pipeline import (
    CustomerFeedbackSurveyPipeline,
    feedback_survey_pipeline
)


class TestCustomerFeedbackSurveyPipeline:

    @pytest.fixture
    def pipeline(self):
        return CustomerFeedbackSurveyPipeline()

    def test_dispatch_post_service_survey(self, pipeline):
        res = pipeline.dispatch_post_service_survey(booking_id=15001, customer_phone="9848011221", preferred_language="te")
        assert res["booking_id"] == 15001
        assert res["status"] == "INVITATION_SENT"
        assert "token=SRV-VJA-15001" in res["survey_url"]

    def test_ingest_survey_response_promoter(self, pipeline):
        res = pipeline.ingest_survey_response(
            booking_id=15001,
            star_rating=5,
            nps_score=10,
            ces_score=7,
            review_comments="చాలా బాగుంది (Very good service)"
        )
        assert res["success"] is True
        assert res["is_critical"] is False
        assert res["supervisor_alert_created"] is False

    def test_ingest_survey_response_critical_dissatisfaction(self, pipeline):
        res = pipeline.ingest_survey_response(
            booking_id=15002,
            star_rating=1,
            nps_score=2,  # Detractor <= 5
            ces_score=1,
            review_comments="Technician arrived very late and AC still leaking water"
        )
        assert res["success"] is True
        assert res["is_critical"] is True
        assert res["supervisor_alert_created"] is True
        assert len(pipeline.supervisor_alerts) >= 1
