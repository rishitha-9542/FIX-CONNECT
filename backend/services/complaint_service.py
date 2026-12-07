"""
FIXCONNECT - Complaint & Dispute Management Service
Handles 8 dispute categories, evidence logs, updates, and administrative resolutions.
"""

from datetime import datetime
from backend.extensions import db
from backend.models import (
    Complaint,
    ComplaintUpdate,
    Booking,
    ComplaintEscalationLog,
    ComplaintCompensationVoucher,
)
from backend.utils.helpers import generate_complaint_id
from backend.services.notification_service import NotificationService
from backend.services.complaint_sla_escalation_engine import complaint_sla_engine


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
    def can_access_complaint(complaint: Complaint, user) -> bool:
        """Checks whether a user is an ADMIN or direct participant on the complaint."""
        if not complaint or not user:
            return False
        if getattr(user, 'role', None) == 'ADMIN':
            return True
        if getattr(user, 'customer_profile', None) and user.customer_profile.id == complaint.customer_id:
            return True
        if getattr(user, 'technician_profile', None) and user.technician_profile.id == complaint.technician_id:
            return True
        return False

    @staticmethod
    def list_complaints(
        status: str = None,
        category: str = None,
        customer_id: int = None,
        technician_id: int = None,
        limit: int = 100,
    ) -> dict:
        """Returns complaints enriched with SLA performance, escalation tier, and vouchers."""
        query = Complaint.query
        if status and status.upper() != 'ALL':
            query = query.filter(Complaint.status == status.upper())
        if category and category.upper() != 'ALL':
            query = query.filter(Complaint.category == category.upper())
        if customer_id is not None:
            query = query.filter(Complaint.customer_id == customer_id)
        if technician_id is not None:
            query = query.filter(Complaint.technician_id == technician_id)

        rows = query.order_by(Complaint.created_at.desc()).limit(limit).all()
        enriched = []
        breached_count = 0
        open_count = 0
        escalated_count = 0

        for complaint in rows:
            created_ts = complaint.created_at or datetime.utcnow()
            loyalty = (
                complaint.customer.loyalty_tier
                if complaint.customer and hasattr(complaint.customer, 'loyalty_tier') and complaint.customer.loyalty_tier
                else "STANDARD"
            )
            sla = complaint_sla_engine.calculate_sla_timelines(
                created_ts, complaint.category, loyalty, complaint.description or ""
            )
            latest_esc = (
                ComplaintEscalationLog.query
                .filter_by(complaint_id=complaint.id)
                .order_by(ComplaintEscalationLog.id.desc())
                .first()
            )
            voucher = (
                ComplaintCompensationVoucher.query
                .filter_by(complaint_id=complaint.id)
                .order_by(ComplaintCompensationVoucher.id.desc())
                .first()
            )

            if complaint.status in ('OPEN', 'INVESTIGATING', 'ESCALATED') and sla['is_breached']:
                breached_count += 1
            if complaint.status in ('OPEN', 'INVESTIGATING'):
                open_count += 1
            if complaint.status == 'ESCALATED':
                escalated_count += 1

            item = complaint.to_dict()
            item['sla_performance'] = sla
            item['latest_escalation'] = latest_esc.to_dict() if latest_esc else None
            item['compensation_voucher'] = voucher.to_dict() if voucher else None
            enriched.append(item)

        return {
            'complaints': enriched,
            'summary': {
                'total': len(enriched),
                'open_active': open_count,
                'escalated': escalated_count,
                'sla_breached': breached_count,
            }
        }

    @staticmethod
    def add_update(complaint_id: str, user_id: int, message: str, status_change: str = None) -> tuple[bool, dict | str]:
        """Adds a message/progress update to a complaint timeline."""
        complaint = db.session.get(Complaint, complaint_id)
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
    def resolve_complaint(
        complaint_id: str,
        admin_id: int,
        resolution_notes: str,
        issue_compensation: bool = False,
    ) -> tuple[bool, dict | str]:
        """Admin resolves dispute, updates status, and optionally issues a SLA compensation voucher."""
        complaint = db.session.get(Complaint, complaint_id)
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

        voucher_data = None
        if issue_compensation:
            ok_v, v_res = complaint_sla_engine.issue_compensation_voucher(
                complaint.id,
                actor_user_id=admin_id,
            )
            if ok_v:
                voucher_data = v_res

        # Notify customer
        if complaint.customer:
            voucher_note = (
                f" Compensation voucher {voucher_data['voucher_code']} issued."
                if voucher_data else ""
            )
            NotificationService.send_notification(
                user_id=complaint.customer.user_id,
                title=f"Dispute #{complaint_id} Resolved",
                message=f"Admin resolution: {resolution_notes}.{voucher_note}",
                notification_type="COMPLAINT_RESOLVED",
                link_url=f"/customer/complaints.html"
            )

        payload = complaint.to_dict()
        if voucher_data:
            payload['compensation_voucher'] = voucher_data
        return True, payload
