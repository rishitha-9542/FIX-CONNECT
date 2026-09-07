"""
FixConnect - Customer Survey, NPS & Trilingual Sentiment Test Suite
Tests 100% offline trilingual sentiment analysis (English, Telugu, Hindi),
root cause deficiency categorization, and aggregate NPS metrics.
"""

import pytest
from backend.services.customer_survey_analytics_service import (
    CustomerSurveyAnalyticsService,
    customer_survey_service
)


class TestCustomerSurveyAnalyticsService:

    @pytest.fixture
    def service(self):
        return CustomerSurveyAnalyticsService()

    def test_trilingual_sentiment_english_positive(self, service):
        res = service.analyze_trilingual_sentiment("The technician was punctual, clean, and excellent in work!")
        assert res["sentiment"] == "POSITIVE"
        assert res["polarity_score"] > 0.5
        assert len(res["detected_deficiencies"]) == 0

    def test_trilingual_sentiment_telugu_positive(self, service):
        res = service.analyze_trilingual_sentiment("చాలా బాగుంది, వెంకట్ రావు గారి సేవ అద్భుతం. సమయానికి వచ్చారు.")
        assert res["sentiment"] == "POSITIVE"
        assert res["polarity_score"] > 0.5

    def test_trilingual_sentiment_hindi_positive(self, service):
        res = service.analyze_trilingual_sentiment("कारीगर समय पर आया, बहुत अच्छा और साफ काम किया। धन्यवाद।")
        assert res["sentiment"] == "POSITIVE"
        assert res["polarity_score"] > 0.5

    def test_trilingual_sentiment_negative_with_deficiency(self, service):
        res = service.analyze_trilingual_sentiment("Very late arrival, waiting for hours and rude behavior")
        assert res["sentiment"] == "NEGATIVE"
        assert "TARDINESS" in res["detected_deficiencies"]
        assert "BEHAVIOR_AND_CLEANLINESS" in res["detected_deficiencies"]

    def test_trilingual_sentiment_telugu_pricing_deficiency(self, service):
        res = service.analyze_trilingual_sentiment("ఎక్కువ డబ్బులు తీసుకున్నారు, అదనపు ఛార్జీ వేసారు.")
        assert res["sentiment"] == "NEGATIVE"
        assert "PRICING_DISPUTE" in res["detected_deficiencies"]

    def test_submit_survey_and_nps_metrics(self, service):
        # Submit 1 Promoter (NPS 10), 1 Detractor (NPS 4)
        service.submit_survey(
            booking_id=101,
            customer_id=1,
            technician_id=10,
            star_rating=5,
            nps_score=10,
            ces_score=7,
            review_text="Excellent service!"
        )
        service.submit_survey(
            booking_id=102,
            customer_id=2,
            technician_id=11,
            star_rating=2,
            nps_score=4,
            ces_score=2,
            review_text="Delay and poor work"
        )

        metrics = service.compute_aggregate_nps_metrics()
        assert metrics["total_surveys"] == 2
        assert metrics["promoter_count"] == 1
        assert metrics["detractor_count"] == 1
        # Net NPS: 50% - 50% = 0.0
        assert metrics["nps_score"] == 0.0
        assert metrics["average_stars"] == 3.5
