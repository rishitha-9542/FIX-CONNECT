"""
FIXCONNECT - Failure Handling & Dispute Service
Handles real-world operational incidents:
- Technician No-Shows
- Running Late
- Contact Attempts
- Reschedules
"""

from datetime import datetime
from backend.extensions import db
from backend.models import Booking, BookingStatusHistory, Complaint
from backend.services.reliability_service import ReliabilityService
from backend.services.notification_service import NotificationService
from backend.utils.helpers import generate_complaint_id


class FailureService:

    @staticmethod
    def report_no_show(booking_id: str, customer_id: int, reason: str = "Technician did not arrive for appointment") -> tuple[bool, dict | str]:
        """Processes customer report of technician no-show and deducts reliability score."""
        booking = Booking.query.get(booking_id)
        if not booking:
            return False, f"Booking '{booking_id}' not found"

        if booking.customer_id != customer_id:
            return False, "You are not authorized for this booking"

        # Apply -15 penalty to technician
        new_score = ReliabilityService.apply_no_show_penalty(booking.technician_id)

        # Log status history
        history = BookingStatusHistory(
            booking_id=booking.id,
            from_status=booking.status,
            to_status='CANCELLED',
            changed_by_user_id=booking.customer.user_id if booking.customer else None,
            notes=f"Customer reported technician NO-SHOW: {reason}. -15 penalty applied to technician."
        )
        db.session.add(history)
        booking.status = 'CANCELLED'
        booking.cancellation_reason = f"NO-SHOW: {reason}"

        # Automatically open high-priority dispute ticket
        cmp_id = generate_complaint_id()
        complaint = Complaint(
            id=cmp_id,
            booking_id=booking.id,
            customer_id=booking.customer_id,
            technician_id=booking.technician_id,
            category='TECHNICIAN_NO_SHOW',
            description=f"Automated No-Show Incident for {booking.id}. Customer remark: {reason}",
            status='OPEN'
        )
        db.session.add(complaint)
        db.session.commit()

        # Notify technician and customer
        if booking.technician:
            NotificationService.send_notification(
                user_id=booking.technician.user_id,
                title="URGENT: No-Show Incident Logged",
                message=f"Customer reported a no-show for booking #{booking.id}. 15 reliability points deducted. Your score is now {new_score}.",
                notification_type="NO_SHOW_PENALTY",
                link_url="/technician/reliability.html"
            )

        if booking.customer:
            NotificationService.send_notification(
                user_id=booking.customer.user_id,
                title="No-Show Report Received",
                message="We sincerely apologize. A high-priority incident ticket has been created and you can rebook with another technician immediately.",
                notification_type="SUPPORT_TICKET",
                link_url=f"/customer/find-service.html"
            )

        return True, {
            'booking_id': booking.id,
            'incident_ticket': cmp_id,
            'technician_new_score': new_score,
            'message': 'No-show report recorded successfully. Technician penalized.'
        }

    handle_no_show = report_no_show

    @staticmethod
    def report_running_late(booking_id: str, technician_id: int, delay_minutes: int, reason: str = "") -> tuple[bool, dict | str]:
        """Technician reports delay on the way to the customer."""
        booking = Booking.query.get(booking_id)
        if not booking:
            return False, f"Booking '{booking_id}' not found"

        if booking.technician_id != technician_id:
            return False, "Unauthorized"

        history = BookingStatusHistory(
            booking_id=booking.id,
            from_status=booking.status,
            to_status=booking.status,
            changed_by_user_id=booking.technician.user_id if booking.technician else None,
            notes=f"Technician notified delay of ~{delay_minutes} mins. Reason: {reason or 'Traffic/Transit delay'}"
        )
        db.session.add(history)
        db.session.commit()

        if booking.customer:
            NotificationService.send_notification(
                user_id=booking.customer.user_id,
                title="Technician Delay Notice",
                message=f"{booking.technician.name} is running approximately {delay_minutes} minutes late due to {reason or 'traffic'}.",
                notification_type="STATUS_UPDATE",
                link_url=f"/customer/track-booking.html?id={booking.id}"
            )

        return True, {
            'booking_id': booking.id,
            'delay_minutes': delay_minutes,
            'message': 'Customer notified of arrival delay.'
        }
