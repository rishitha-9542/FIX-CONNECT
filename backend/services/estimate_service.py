"""
FIXCONNECT - Repair Estimate Service
Transparent cost breakdown (Parts, Labor, Inspection ₹199).
Handles customer APPROVE_REPAIR vs DEFER_REPAIR decisions.
"""

from datetime import datetime
from backend.extensions import db
from backend.models import Estimate, EstimateItem, Inspection, Booking, BookingStatusHistory, Payment
from backend.validators.input_validators import validate_estimate_input
from backend.services.notification_service import NotificationService
from backend.utils.helpers import generate_transaction_id


class EstimateService:

    @staticmethod
    def create_estimate(booking_id: str | dict, technician_id: int = None, data: dict = None) -> tuple[bool, dict | str]:
        """Creates transparent repair estimate with parts, labor, and ₹199 inspection fee."""
        if isinstance(booking_id, dict):
            data = booking_id
            booking_id = data.get('booking_id')
            technician_id = data.get('technician_id', 1)

        booking = Booking.query.get(booking_id)
        if not booking:
            return False, f"Booking '{booking_id}' not found"

        if booking.technician_id != technician_id:
            return False, "You are not authorized to create an estimate for this booking"

        inspection = Inspection.query.filter_by(booking_id=booking_id).first()
        if not inspection:
            inspection = Inspection(
                booking_id=booking.id,
                technician_id=technician_id,
                diagnosed_problem=booking.problem_description or "Inspection Diagnostic Findings",
                root_cause="Identified during doorstep technical diagnosis",
                inspection_fee=199.00,
                status='COMPLETED'
            )
            db.session.add(inspection)
            db.session.flush()

        is_valid, errors = validate_estimate_input(data)
        if not is_valid:
            return False, "; ".join(errors)

        parts_cost = float(data.get('parts_cost', 0.0))
        if parts_cost == 0.0 and 'parts' in data:
            parts_cost = sum(float(p.get('unit_price', 0)) * int(p.get('quantity', 1)) for p in data.get('parts', []))

        labor_cost = float(data.get('labor_cost', data.get('labor_charges', 0.0)))
        inspection_fee = 199.00  # Transparent doorstep inspection fee
        total_amount = parts_cost + labor_cost + inspection_fee

        estimate = Estimate.query.filter_by(booking_id=booking_id).first()
        if not estimate:
            estimate = Estimate(
                booking_id=booking.id,
                inspection_id=inspection.id,
                parts_cost=parts_cost,
                labor_cost=labor_cost,
                inspection_fee=inspection_fee,
                total_amount=total_amount,
                decision='PENDING'
            )
            db.session.add(estimate)
            db.session.flush()
        else:
            estimate.parts_cost = parts_cost
            estimate.labor_cost = labor_cost
            estimate.inspection_fee = inspection_fee
            estimate.total_amount = total_amount
            estimate.decision = 'PENDING'
            # Remove existing items to overwrite
            EstimateItem.query.filter_by(estimate_id=estimate.id).delete()

        # Add line items
        items_data = data.get('items', [])
        if items_data and isinstance(items_data, list):
            for item in items_data:
                ei = EstimateItem(
                    estimate_id=estimate.id,
                    item_type=item.get('item_type', 'PART'),
                    description=item.get('description', 'Service item'),
                    quantity=int(item.get('quantity', 1)),
                    unit_price=float(item.get('unit_price', 0.0)),
                    total_price=float(item.get('total_price', 0.0))
                )
                db.session.add(ei)
        else:
            # Default line items if not specified
            if parts_cost > 0:
                db.session.add(EstimateItem(
                    estimate_id=estimate.id, item_type='PART',
                    description='Genuine OEM Replacement Spare Parts',
                    quantity=1, unit_price=parts_cost, total_price=parts_cost
                ))
            if labor_cost > 0:
                db.session.add(EstimateItem(
                    estimate_id=estimate.id, item_type='LABOR',
                    description='Technician Disassembly, Repair & Calibration Labor',
                    quantity=1, unit_price=labor_cost, total_price=labor_cost
                ))
            db.session.add(EstimateItem(
                estimate_id=estimate.id, item_type='INSPECTION',
                description='Doorstep Diagnostic Visit Fee',
                quantity=1, unit_price=199.00, total_price=199.00
            ))

        # Advance booking status to WAITING_FOR_APPROVAL
        booking.status = 'WAITING_FOR_APPROVAL'
        history = BookingStatusHistory(
            booking_id=booking.id,
            from_status='INSPECTION_COMPLETED',
            to_status='WAITING_FOR_APPROVAL',
            changed_by_user_id=booking.technician.user_id if booking.technician else None,
            notes=f"Estimate of ₹{total_amount:,.2f} prepared (Parts: ₹{parts_cost}, Labor: ₹{labor_cost}, Inspection: ₹199). Waiting for customer decision."
        )
        db.session.add(history)
        db.session.commit()

        # Notify customer
        if booking.customer:
            NotificationService.send_notification(
                user_id=booking.customer.user_id,
                title=f"Repair Estimate Ready: ₹{total_amount:,.2f}",
                message=f"Technician {booking.technician.name} has submitted the repair estimate for #{booking.id}. Please review and approve.",
                notification_type="ESTIMATE_READY",
                link_url=f"/customer/estimates.html?id={booking.id}"
            )

        return True, estimate.to_dict()

    @staticmethod
    def handle_customer_decision(booking_id: str, customer_id: int, decision: str, notes: str = None) -> tuple[bool, dict | str]:
        """
        Processes customer decision on estimate:
        - 'APPROVE': transitions to REPAIR_APPROVED
        - 'DEFER': customer pays ONLY the ₹199 inspection fee; transitions to REPAIR_DEFERRED
        """
        booking = Booking.query.get(booking_id)
        if not booking:
            return False, f"Booking '{booking_id}' not found"

        if booking.customer_id != customer_id:
            return False, "You are not authorized to respond to this estimate"

        estimate = Estimate.query.filter_by(booking_id=booking_id).first()
        if not estimate:
            return False, "Estimate record not found"

        decision_upper = decision.upper().strip()
        if 'APPROVE' in decision_upper:
            decision_upper = 'APPROVE'
        elif 'DEFER' in decision_upper or 'LATER' in decision_upper or 'DECLINE' in decision_upper:
            decision_upper = 'DEFER'
        if decision_upper not in ['APPROVE', 'DEFER']:
            return False, "Decision must be either 'APPROVE' or 'DEFER'"

        now = datetime.utcnow()
        estimate.decision_at = now
        estimate.decision_notes = notes

        if decision_upper == 'APPROVE':
            estimate.decision = 'APPROVED'
            booking.status = 'REPAIR_APPROVED'
            history = BookingStatusHistory(
                booking_id=booking.id,
                from_status='WAITING_FOR_APPROVAL',
                to_status='REPAIR_APPROVED',
                changed_by_user_id=booking.customer.user_id if booking.customer else None,
                notes=f"Customer approved full estimate of ₹{float(estimate.total_amount):,.2f}. Technician can start repair."
            )
            db.session.add(history)
            db.session.commit()

            # Notify technician
            if booking.technician:
                NotificationService.send_notification(
                    user_id=booking.technician.user_id,
                    title=f"Estimate Approved for #{booking.id}",
                    message=f"Customer {booking.customer.name} approved the estimate of ₹{float(estimate.total_amount):,.2f}. Proceed with repair.",
                    notification_type="ESTIMATE_APPROVED",
                    link_url=f"/technician/active-job.html?id={booking.id}"
                )

        else:  # DEFER (Repair Later)
            estimate.decision = 'DEFERRED'
            booking.status = 'REPAIR_DEFERRED'

            # Strict Business Rule: Customer pays ONLY ₹199 inspection fee
            history = BookingStatusHistory(
                booking_id=booking.id,
                from_status='WAITING_FOR_APPROVAL',
                to_status='REPAIR_DEFERRED',
                changed_by_user_id=booking.customer.user_id if booking.customer else None,
                notes="Customer opted for 'Repair Later'. Only doorstep inspection fee of ₹199.00 is due."
            )
            db.session.add(history)
            db.session.commit()

            # Notify technician
            if booking.technician:
                NotificationService.send_notification(
                    user_id=booking.technician.user_id,
                    title=f"Repair Deferred for #{booking.id}",
                    message=f"Customer opted for Repair Later. Standard inspection fee of ₹199.00 is due.",
                    notification_type="REPAIR_DEFERRED",
                    link_url=f"/technician/active-job.html?id={booking.id}"
                )

        return True, {
            'decision': estimate.decision,
            'booking_status': booking.status,
            'payable_amount': float(estimate.total_amount) if estimate.decision == 'APPROVED' else 199.00
        }

    decide_estimate = handle_customer_decision
