"""
FIXCONNECT - Admin Operations Service
Computes real-time platform statistics, manages technician governance, and updates knowledge base.
"""

from backend.extensions import db
from backend.models import (
    Customer, Technician, Booking, Payment, Complaint,
    TechnicianVerification, DeviceCategory, Problem, Solution, Reliability
)


class AdminService:

    @staticmethod
    def get_dashboard_kpis() -> dict:
        """Calculates live platform KPIs from database."""
        total_customers = Customer.query.count()
        total_technicians = Technician.query.count()

        active_bookings = Booking.query.filter(
            Booking.status.notin_(['COMPLETED', 'CANCELLED', 'REPAIR_DEFERRED'])
        ).count()

        completed_repairs = Booking.query.filter_by(status='COMPLETED').count()
        pending_verifications = TechnicianVerification.query.filter_by(status='PENDING').count()
        open_complaints = Complaint.query.filter(Complaint.status.in_(['OPEN', 'INVESTIGATING'])).count()

        # Total no-shows from reliability records
        all_rels = Reliability.query.all()
        total_no_shows = sum(r.no_shows for r in all_rels)

        # Revenue
        completed_payments = Payment.query.filter_by(payment_status='COMPLETED').all()
        total_revenue = sum(float(p.amount) for p in completed_payments)

        # Average rating across technicians
        all_techs = Technician.query.all()
        avg_rating = round(sum(float(t.rating) for t in all_techs) / max(1, len(all_techs)), 2)

        return {
            'total_customers': total_customers,
            'total_technicians': total_technicians,
            'active_bookings': active_bookings,
            'completed_repairs': completed_repairs,
            'pending_verifications': pending_verifications,
            'open_complaints': open_complaints,
            'total_no_shows': total_no_shows,
            'total_revenue': round(total_revenue, 2),
            'platform_revenue_share': round(total_revenue * 0.10, 2),
            'avg_technician_rating': avg_rating
        }

    @staticmethod
    def verify_technician(technician_id: int, admin_id: int, approve: bool, reason: str = "") -> tuple[bool, str]:
        """Approves or rejects technician verification."""
        tech = Technician.query.get(technician_id)
        if not tech:
            return False, "Technician not found"

        ver = TechnicianVerification.query.filter_by(technician_id=technician_id).first()
        if approve:
            tech.is_verified = True
            tech.status = 'ACTIVE'
            if ver:
                ver.status = 'VERIFIED'
                ver.verified_by = admin_id
            db.session.commit()
            return True, f"Technician {tech.name} has been verified and activated."
        else:
            tech.is_verified = False
            if ver:
                ver.status = 'REJECTED'
                ver.rejection_reason = reason
            db.session.commit()
            return True, f"Verification for technician {tech.name} was rejected."

    @staticmethod
    def set_technician_status(technician_id: int, status: str) -> tuple[bool, str]:
        """Sets technician account status: ACTIVE, UNDER_REVIEW, SUSPENDED, BLOCKED."""
        tech = Technician.query.get(technician_id)
        if not tech:
            return False, "Technician not found"

        if status not in ['ACTIVE', 'UNDER_REVIEW', 'SUSPENDED', 'BLOCKED']:
            return False, "Invalid status"

        tech.status = status
        if status in ['SUSPENDED', 'BLOCKED']:
            tech.availability = 'OFFLINE'
            if tech.reliability_record:
                tech.reliability_record.is_suspended = True

        db.session.commit()
        return True, f"Technician {tech.name} status updated to {status}."
