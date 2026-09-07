"""
FixConnect - Customer Feedback Survey Pipeline & Dissatisfaction Escalation Engine
Dispatches automated trilingual post-service feedback invitations via SMS & WhatsApp,
tracks survey response rates, and auto-escalates low ratings (NPS < 6) to senior supervisors.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple


class CustomerFeedbackSurveyPipeline:
    """
    Automated CSAT / NPS Survey Ingestion and Customer Protection Pipeline.
    """

    def __init__(self):
        self.dispatched_surveys: Dict[int, Dict[str, Any]] = {}
        self.supervisor_alerts: List[Dict[str, Any]] = []

    def dispatch_post_service_survey(
        self,
        booking_id: int,
        customer_phone: str,
        preferred_language: str = "te"
    ) -> Dict[str, Any]:
        """
        Sends automated survey invitation link via preferred language template.
        """
        survey_token = f"SRV-VJA-{booking_id}"
        survey_record = {
            "booking_id": booking_id,
            "customer_phone": customer_phone,
            "preferred_language": preferred_language,
            "survey_token": survey_token,
            "survey_url": f"https://fixconnect.in/survey?token={survey_token}",
            "dispatched_at": datetime.now().isoformat(),
            "status": "INVITATION_SENT",
            "response": None
        }

        self.dispatched_surveys[booking_id] = survey_record
        return survey_record

    def ingest_survey_response(
        self,
        booking_id: int,
        star_rating: int,
        nps_score: int,
        ces_score: int,
        review_comments: str = "",
        deficiency_tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Ingests customer survey answers.
        If rating is poor (<= 2 stars or NPS <= 5), instantly alerts supervisor on duty.
        """
        survey = self.dispatched_surveys.get(booking_id)
        if not survey:
            # Create ad-hoc record
            survey = self.dispatch_post_service_survey(booking_id, "9848011221")

        is_critical_dissatisfaction = (star_rating <= 2) or (nps_score <= 5)

        survey["status"] = "COMPLETED"
        survey["response"] = {
            "star_rating": star_rating,
            "nps_score": nps_score,
            "ces_score": ces_score,
            "review": review_comments,
            "tags": deficiency_tags or [],
            "submitted_at": datetime.now().isoformat(),
            "is_critical": is_critical_dissatisfaction
        }

        if is_critical_dissatisfaction:
            alert = {
                "alert_id": f"ALT-DIS-{booking_id}",
                "booking_id": booking_id,
                "nps": nps_score,
                "stars": star_rating,
                "reason": review_comments or "Low rating received without comment",
                "supervisor_assigned": "Vijayawada Operations Duty Lead",
                "status": "PENDING_CALL_BACK",
                "triggered_at": datetime.now().isoformat()
            }
            self.supervisor_alerts.append(alert)

        return {
            "success": True,
            "booking_id": booking_id,
            "is_critical": is_critical_dissatisfaction,
            "supervisor_alert_created": is_critical_dissatisfaction
        }


# Global singleton instance
feedback_survey_pipeline = CustomerFeedbackSurveyPipeline()
