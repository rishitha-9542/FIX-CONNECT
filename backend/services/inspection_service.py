"""
FIXCONNECT - Doorstep Inspection Service
Creates and retrieves technician diagnostic visit findings.
"""

from backend.extensions import db
from backend.models import Inspection, Booking, BookingStatusHistory
from backend.services.notification_service import NotificationService


class InspectionService:

    @staticmethod
    def record_inspection(booking_id: str, technician_id: int, data: dict) -> tuple[bool, dict | str]:
        """Records diagnostic inspection findings and updates booking status."""
        booking = Booking.query.get(booking_id)
        if not booking:
            return False, f"Booking '{booking_id}' not found"

        if booking.technician_id != technician_id:
            return False, "You are not authorized to inspect this booking"

        diagnosed = (data.get('diagnosed_problem') or data.get('findings') or '').strip()
        root_cause = (data.get('root_cause') or data.get('findings') or 'Diagnostic inspection completed').strip()
        if not diagnosed:
            return False, "Diagnosed problem or inspection findings are required"

        inspection = Inspection.query.filter_by(booking_id=booking_id).first()
        if not inspection:
            inspection = Inspection(
                booking_id=booking.id,
                technician_id=technician_id,
                diagnosed_problem=diagnosed,
                root_cause=root_cause,
                required_parts=data.get('required_parts', ''),
                labor_details=data.get('labor_details', ''),
                inspection_fee=199.00,  # Standard ₹199 doorstep diagnostic fee
                notes=data.get('notes', ''),
                status='COMPLETED'
            )
            db.session.add(inspection)
        else:
            inspection.diagnosed_problem = diagnosed
            inspection.root_cause = root_cause
            inspection.required_parts = data.get('required_parts', inspection.required_parts)
            inspection.labor_details = data.get('labor_details', inspection.labor_details)
            inspection.notes = data.get('notes', inspection.notes)

        # Transition booking status to INSPECTION_COMPLETED
        if booking.status in ['ARRIVED', 'INSPECTION_STARTED']:
            booking.status = 'INSPECTION_COMPLETED'
            history = BookingStatusHistory(
                booking_id=booking.id,
                from_status='INSPECTION_STARTED',
                to_status='INSPECTION_COMPLETED',
                changed_by_user_id=booking.technician.user_id if booking.technician else None,
                notes='Technician finished doorstep diagnosis. Ready to prepare repair estimate.'
            )
            db.session.add(history)

        db.session.commit()

        # Notify customer
        if booking.customer:
            NotificationService.send_notification(
                user_id=booking.customer.user_id,
                title=f"Inspection Complete for #{booking.id}",
                message=f"{booking.technician.name} has diagnosed the issue: {diagnosed}. Estimate will be provided shortly.",
                notification_type="INSPECTION_COMPLETE",
                link_url=f"/customer/inspections.html?id={booking.id}"
            )

        return True, inspection.to_dict()

    @staticmethod
    def get_inspection_by_booking(booking_id: str) -> dict | None:
        """Retrieves inspection record for a given booking."""
        inspection = Inspection.query.filter_by(booking_id=booking_id).first()
        return inspection.to_dict() if inspection else None

    @classmethod
    def create_inspection(cls, *args, **kwargs):
        """Flexible interface for creating an inspection record."""
        if len(args) == 3:
            return cls.record_inspection(args[0], args[1], args[2])
        elif len(args) == 1 and isinstance(args[0], dict):
            d = args[0]
            return cls.record_inspection(d.get('booking_id'), d.get('technician_id'), d)
        elif 'data' in kwargs:
            b_id = kwargs.get('booking_id') or kwargs['data'].get('booking_id')
            t_id = kwargs.get('technician_id') or kwargs['data'].get('technician_id')
            return cls.record_inspection(b_id, t_id, kwargs['data'])
        elif 'booking_id' in kwargs:
            return cls.record_inspection(kwargs.get('booking_id'), kwargs.get('technician_id'), kwargs)
        return False, "Invalid inspection arguments"

    create_or_update_inspection = record_inspection
