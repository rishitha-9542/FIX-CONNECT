"""
FIXCONNECT - Complaint & Dispute Management Service
Handles 8 dispute categories, evidence logs, updates, and administrative resolutions.
"""

from datetime import datetime
from backend.extensions import db
from backend.models import Complaint, ComplaintUpdate, Booking
from backend.utils.helpers import generate_complaint_id
from backend.services.notification_service import NotificationService


class ComplaintService:

    @staticmethod
    def create_complaint(customer_id: int, booking_id: str, category: str, description: str, is_warranty: bool = False) -> tuple[bool, dict | str]:
        """Files a new dispute/complaint for a booking."""
        booking = Booking.query.get(booking_id)
        if not booking:
            return False, f"Booking '{booking_id}' not found"

        if booking.customer_id != customer_id:
            return False, "You are not authorized to file a complaint for this booking"

        valid_categories = [
            'TECHNICIAN_NO_SHOW', 'WRONG_ESTIMATE', 'POOR_REPAIR',
            'FALSE_COMPLETION', 'OVERCHARGING', 'UNPROFESSIONAL_BEHAVIOR',
            'SAME_PROBLEM_RETURNED', 'OTHER'
        ]
        cat_upper = category.upper().strip()
        if cat_upper not in valid_categories:
            return False, f"Invalid category '{category}'. Allowed: {', '.join(valid_categories)}"

        cmp_id = generate_complaint_id()
        complaint = Complaint(
            id=cmp_id,
            booking_id=booking.id,
            customer_id=customer_id,
            technician_id=booking.technician_id,
            category=cat_upper,
            description=description.strip(),
            is_warranty_claim=is_warranty,
            status='OPEN'
        )
        db.session.add(complaint)
        db.session.flush()

        initial_update = ComplaintUpdate(
            complaint_id=complaint.id,
            user_id=booking.customer.user_id if booking.customer else customer_id,
            message="Dispute filed by customer.",
            status_change='OPEN'
        )
        db.session.add(initial_update)
        db.session.commit()

        # Notify technician
        if booking.technician:
            NotificationService.send_notification(
                user_id=booking.technician.user_id,
                title=f"Dispute Ticket #{cmp_id} Filed",
                message=f"Customer filed a dispute regarding booking #{booking.id}: {cat_upper}.",
                notification_type="COMPLAINT_FILED",
                link_url=f"/technician/reviews.html"
            )

        return True, complaint.to_dict()

    @staticmethod
    def add_update(complaint_id: str, user_id: int, message: str, status_change: str = None) -> tuple[bool, dict | str]:
        """Adds a message/progress update to a complaint timeline."""
        complaint = Complaint.query.get(complaint_id)
        if not complaint:
            return False, f"Complaint '{complaint_id}' not found"

        update = ComplaintUpdate(
            complaint_id=complaint.id,
            user_id=user_id,
            message=message.strip(),
            status_change=status_change
        )
        db.session.add(update)

        if status_change and status_change in ['OPEN', 'INVESTIGATING', 'RESOLVED', 'ESCALATED']:
            complaint.status = status_change
            if status_change == 'RESOLVED':
                complaint.resolved_at = datetime.utcnow()

        db.session.commit()
        return True, update.to_dict()

    @staticmethod
    def resolve_complaint(complaint_id: str, admin_id: int, resolution_notes: str) -> tuple[bool, dict | str]:
        """Admin resolves dispute and updates status."""
        complaint = Complaint.query.get(complaint_id)
        if not complaint:
            return False, f"Complaint '{complaint_id}' not found"

        complaint.status = 'RESOLVED'
        complaint.resolution_notes = resolution_notes.strip()
        complaint.resolved_by = admin_id
        complaint.resolved_at = datetime.utcnow()

        update = ComplaintUpdate(
            complaint_id=complaint.id,
            user_id=admin_id,
            message=f"Dispute resolved by Operations Admin: {resolution_notes}",
            status_change='RESOLVED'
        )
        db.session.add(update)
        db.session.commit()

        # Notify customer
        if complaint.customer:
            NotificationService.send_notification(
                user_id=complaint.customer.user_id,
                title=f"Dispute #{complaint_id} Resolved",
                message=f"Admin resolution: {resolution_notes}",
                notification_type="COMPLAINT_RESOLVED",
                link_url=f"/customer/complaints.html"
            )

        return True, complaint.to_dict()
