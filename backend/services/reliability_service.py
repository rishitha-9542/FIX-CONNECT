"""
FIXCONNECT - Reliability Engine & Governance Service
Maintains technician metrics, calculates dynamic scores, and enforces governance thresholds.
"""

from datetime import datetime
from backend.extensions import db
from backend.models import Reliability, Technician, BookingStatusHistory
from backend.services.notification_service import NotificationService


class ReliabilityService:

    PENALTY_NO_SHOW = 15
    PENALTY_LATE = 3
    PENALTY_POOR_REPAIR = 10

    THRESHOLD_WARNING = 80
    THRESHOLD_REVIEW = 70
    THRESHOLD_SUSPENSION = 60

    @classmethod
    def get_or_create_reliability(cls, technician_id: int) -> Reliability:
        rel = Reliability.query.filter_by(technician_id=technician_id).first()
        if not rel:
            tech = Technician.query.get(technician_id)
            rating = float(tech.rating) if tech else 5.0
            rel = Reliability(
                technician_id=technician_id,
                rating=rating,
                completed_jobs=tech.completed_jobs if tech else 0,
                no_shows=0,
                cancellations=0,
                response_rate=100.0,
                on_time_rate=100.0,
                reliability_score=95,
                warning_count=0,
                is_suspended=False
            )
            db.session.add(rel)
            db.session.commit()
        return rel

    @classmethod
    def recalculate_score(cls, technician_id: int) -> int:
        """
        Recalculates reliability score out of 100 based on formula:
        Baseline = (Rating / 5) * 30 + (OnTime * 0.35) + (Response * 0.35)
        Penalties = (NoShows * 15) + (Cancellations * 5)
        """
        rel = cls.get_or_create_reliability(technician_id)
        tech = Technician.query.get(technician_id)

        rating_f = float(rel.rating)
        ontime_f = float(rel.on_time_rate)
        resp_f = float(rel.response_rate)

        # Base 100-point formula
        baseline = (rating_f / 5.0) * 30.0 + (ontime_f * 0.35) + (resp_f * 0.35)

        # Deductions
        deductions = (rel.no_shows * cls.PENALTY_NO_SHOW) + (rel.cancellations * 5)
        new_score = int(round(max(0.0, min(100.0, baseline - deductions))))

        rel.reliability_score = new_score
        rel.last_evaluated_at = datetime.utcnow()

        if tech:
            tech.reliability_score = new_score
            tech.no_shows = rel.no_shows
            tech.rating = rel.rating

            # Automated Governance Enforcement
            if new_score < cls.THRESHOLD_SUSPENSION or rel.no_shows >= 3:
                rel.is_suspended = True
                tech.status = 'SUSPENDED'
                tech.availability = 'OFFLINE'
                NotificationService.send_notification(
                    user_id=tech.user_id,
                    title="Account Suspended: Low Reliability Score",
                    message=f"Your reliability score has dropped to {new_score}. Your technician account is temporarily suspended pending operations review.",
                    notification_type="GOVERNANCE_SUSPENSION"
                )
            elif new_score < cls.THRESHOLD_REVIEW:
                tech.status = 'UNDER_REVIEW'
            elif new_score < cls.THRESHOLD_WARNING:
                rel.warning_count += 1
                NotificationService.send_notification(
                    user_id=tech.user_id,
                    title="Reliability Warning Alert",
                    message=f"Your reliability score is at {new_score}. Scores below 80 risk administrative suspension. Maintain on-time arrival and avoid cancellations.",
                    notification_type="GOVERNANCE_WARNING"
                )

        db.session.commit()
        return new_score

    @classmethod
    def apply_no_show_penalty(cls, technician_id: int) -> int:
        """Applies severe -15 point penalty for a confirmed technician no-show."""
        rel = cls.get_or_create_reliability(technician_id)
        rel.no_shows += 1
        # Also drop on-time rate
        rel.on_time_rate = max(0.0, float(rel.on_time_rate) - 6.0)
        return cls.recalculate_score(technician_id)

    @classmethod
    def report_late_arrival(cls, booking_id: str, delay_minutes: int, reason: str = "", technician_id: int = None) -> None:
        """Applies late arrival penalty points to technician."""
        try:
            from backend.models import Booking
            booking = Booking.query.get(booking_id) if booking_id else None
            tid = technician_id or (booking.technician_id if booking else None)
            if tid:
                rel = cls.get_or_create_reliability(tid)
                rel.on_time_rate = max(0.0, float(rel.on_time_rate) - 3.0)
                cls.recalculate_score(tid)
        except Exception:
            pass

