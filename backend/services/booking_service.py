"""
FIXCONNECT - Booking Workflow & State Machine Service
Enforces strict rules:
1. Booking Fee is strictly ₹0.00.
2. Double-booking prevention for overlapping slots.
3. 10-stage sequential state machine validation.
"""

from datetime import datetime, date
from backend.extensions import db
from backend.models import Booking, BookingStatusHistory, Technician, Customer, User
from backend.validators.input_validators import validate_booking_input, validate_status_transition
from backend.utils.helpers import generate_booking_id
from backend.services.notification_service import NotificationService
from backend.services.scheduler_service import SchedulerService


class BookingService:

    @staticmethod
    def create_booking(customer_id: int | dict, data: dict = None) -> tuple[bool, dict | str]:
        """Creates a new booking with ₹0 booking fee and double-booking protection."""
        if isinstance(customer_id, dict):
            data = customer_id
            customer_id = data.get('customer_id', 1)

        # Normalize field names and defaults
        if data:
            if 'address' not in data:
                data['address'] = data.get('customer_address') or data.get('address_line') or ''
            if 'area' not in data and data.get('customer_area'):
                data['area'] = data.get('customer_area')
            if 'pincode' not in data:
                data['pincode'] = data.get('customer_pincode') or '520010'
            if 'device_category' not in data:
                data['device_category'] = data.get('category') or data.get('device_type') or 'General Appliance'
            if 'problem_description' not in data:
                data['problem_description'] = data.get('symptom') or data.get('customer_notes') or data.get('notes') or 'Appliance inspection and diagnostic request'
            if 'time_slot' in data:
                ts = str(data['time_slot']).upper()
                if any(x in ts for x in ['09', '10', '11', 'MORNING', 'AM']):
                    data['time_slot'] = 'MORNING'
                elif any(x in ts for x in ['12', '01', '02', '03', '04', 'AFTERNOON']):
                    data['time_slot'] = 'AFTERNOON'
                else:
                    data['time_slot'] = 'EVENING'
            if not data.get('technician_id'):
                active_tech = Technician.query.filter_by(status='ACTIVE').first() or Technician.query.first()
                if active_tech:
                    data['technician_id'] = active_tech.id
                else:
                    data['technician_id'] = 1

        is_valid, errors = validate_booking_input(data)
        if not is_valid:
            return False, "; ".join(errors)

        tech_id = int(data['technician_id'])
        technician = Technician.query.get(tech_id)
        if not technician:
            # Fallback to any active technician if specific ID was invalid
            technician = Technician.query.filter_by(status='ACTIVE').first() or Technician.query.first()
            if not technician:
                return False, "Selected technician was not found"
            tech_id = technician.id
            data['technician_id'] = tech_id

        customer = Customer.query.get(customer_id)
        if not customer:
            return False, "Customer profile not found"

        # Parse booking date
        try:
            b_date = datetime.strptime(data['booking_date'], '%Y-%m-%d').date()
        except ValueError:
            return False, "Invalid date format. Use YYYY-MM-DD"

        if b_date < date.today():
            return False, "Booking date cannot be in the past"

        time_slot = data['time_slot']

        # Prevent double booking for the same technician, date, and slot
        existing = Booking.query.filter(
            Booking.technician_id == tech_id,
            Booking.booking_date == b_date,
            Booking.time_slot == time_slot,
            Booking.status.notin_(['CANCELLED', 'COMPLETED', 'REPAIR_DEFERRED'])
        ).first()

        if existing:
            return False, f"Technician {technician.name} already has a confirmed booking for {b_date} during the {time_slot} slot. Please select another slot or technician."

        booking_id = generate_booking_id()
        # Guarantee unique ID
        while Booking.query.get(booking_id):
            booking_id = generate_booking_id()

        # Core Rule: Booking Fee is strictly ₹0.00
        booking = Booking(
            id=booking_id,
            customer_id=customer.id,
            technician_id=technician.id,
            device_category=data.get('device_category', 'General Appliance'),
            device_brand=data.get('device_brand', ''),
            device_model=data.get('device_model', ''),
            problem_description=data.get('problem_description', ''),
            booking_date=b_date,
            time_slot=time_slot,
            customer_address=data.get('address', customer.address),
            customer_area=data.get('area', customer.area),
            customer_pincode=str(data.get('pincode', customer.pincode)),
            customer_lat=float(data.get('latitude', customer.latitude)),
            customer_lon=float(data.get('longitude', customer.longitude)),
            booking_fee=0.00,  # STRICT: ₹0 visit booking fee
            status='BOOKED'
        )
        db.session.add(booking)
        db.session.flush()

        # Record Initial Status History
        history = BookingStatusHistory(
            booking_id=booking.id,
            from_status=None,
            to_status='BOOKED',
            changed_by_user_id=customer.user_id,
            notes='Visit booked with zero upfront fee (Doorstep visit booking fee: ₹0)'
        )
        db.session.add(history)
        db.session.commit()

        SchedulerService.reserve_slot(
            technician_id=technician.id,
            slot_date=b_date.isoformat(),
            time_slot=time_slot,
            booking_id=booking.id,
            locality=booking.customer_area or 'Benz Circle',
        )

        # Send notifications
        NotificationService.send_notification(
            user_id=technician.user_id,
            title=f"New Booking Request #{booking.id}",
            message=f"New repair request for {booking.device_category} from {customer.name} for {b_date} ({time_slot}).",
            notification_type="BOOKING_REQUEST",
            link_url=f"/technician/requests.html"
        )
        NotificationService.send_notification(
            user_id=customer.user_id,
            title=f"Booking Confirmed #{booking.id}",
            message=f"Your visit booking with {technician.name} is confirmed for {b_date}. Booking fee: ₹0.",
            notification_type="BOOKING_CONFIRMED",
            link_url=f"/customer/track-booking.html?id={booking.id}"
        )

        return True, booking.to_dict()

    @staticmethod
    def transition_status(booking_id: str, next_status: str, changed_by_user_id: int, notes: str = None) -> tuple[bool, dict | str]:
        """Transitions booking to next state with strict 10-stage validation."""
        booking = Booking.query.get(booking_id)
        if not booking:
            return False, f"Booking '{booking_id}' not found"

        current_status = booking.status
        is_valid, err_msg = validate_status_transition(current_status, next_status)
        if not is_valid:
            return False, err_msg

        # Update status
        booking.status = next_status
        history = BookingStatusHistory(
            booking_id=booking.id,
            from_status=current_status,
            to_status=next_status,
            changed_by_user_id=changed_by_user_id,
            notes=notes or f"Status transitioned from {current_status} to {next_status}"
        )
        db.session.add(history)
        db.session.commit()

        # Notify relevant parties based on status
        cust_user_id = booking.customer.user_id if booking.customer else None
        tech_user_id = booking.technician.user_id if booking.technician else None

        if next_status == 'ACCEPTED' and cust_user_id:
            NotificationService.send_notification(
                user_id=cust_user_id,
                title=f"Technician Accepted Booking #{booking.id}",
                message=f"{booking.technician.name} has accepted your repair booking.",
                notification_type="STATUS_UPDATE",
                link_url=f"/customer/track-booking.html?id={booking.id}"
            )
        elif next_status == 'ON_THE_WAY' and cust_user_id:
            NotificationService.send_notification(
                user_id=cust_user_id,
                title="Technician Is On The Way",
                message=f"{booking.technician.name} has departed and is en route to your address.",
                notification_type="STATUS_UPDATE",
                link_url=f"/customer/track-booking.html?id={booking.id}"
            )
        elif next_status == 'ARRIVED' and cust_user_id:
            NotificationService.send_notification(
                user_id=cust_user_id,
                title="Technician Has Arrived",
                message=f"{booking.technician.name} has arrived at your doorstep.",
                notification_type="STATUS_UPDATE",
                link_url=f"/customer/track-booking.html?id={booking.id}"
            )
        elif next_status == 'COMPLETED':
            if cust_user_id:
                NotificationService.send_notification(
                    user_id=cust_user_id,
                    title="Repair Completed Successfully",
                    message="Your appliance repair is completed. 30-day warranty is now active.",
                    notification_type="REPAIR_COMPLETED",
                    link_url=f"/customer/repair-history.html"
                )

        return True, booking.to_dict()

    @staticmethod
    def get_booking_details(booking_id: str) -> dict | None:
        """Retrieves booking details with history, inspection, estimate, and payment."""
        booking = Booking.query.get(booking_id)
        if not booking:
            return None

        result = booking.to_dict()
        result['status_history'] = [h.to_dict() for h in booking.status_history.order_by(BookingStatusHistory.created_at.asc())]
        result['inspection'] = booking.inspection.to_dict() if booking.inspection else None
        result['estimate'] = booking.estimate.to_dict() if booking.estimate else None
        result['payments'] = [p.to_dict() for p in booking.payments]
        result['review'] = booking.review.to_dict() if booking.review else None
        return result

    @staticmethod
    def get_booking_by_id(booking_id: str):
        """Retrieves booking record model or tuple for testing and services."""
        booking = Booking.query.get(booking_id)
        if booking:
            return booking, 200
        return None, 404

    @staticmethod
    def update_status(booking_id: str, next_status: str, actor_id: int = 1, actor_role: str = None, changed_by_user_id: int = None, notes: str = None):
        """Convenience method to transition booking status."""
        user_id = changed_by_user_id if changed_by_user_id is not None else (actor_id or 1)
        # Map common aliases
        status_map = {
            'INSPECTING': 'INSPECTION_STARTED',
            'REPAIR_LATER': 'REPAIR_DEFERRED',
            'APPROVED': 'REPAIR_APPROVED'
        }
        normalized_status = status_map.get(next_status, next_status)
        return BookingService.transition_status(booking_id, normalized_status, user_id, notes)

    @staticmethod
    def _normalize_time_slot(raw_slot: str) -> str:
        ts = str(raw_slot or '').upper().strip()
        if any(x in ts for x in ['09', '10', '11', '12', 'MORNING', 'AM', 'SLOT_09_11', 'SLOT_11_13']):
            return 'MORNING'
        if any(x in ts for x in ['02', '03', '04', '14', '15', 'AFTERNOON', 'SLOT_14_16']):
            return 'AFTERNOON'
        if any(x in ts for x in ['05', '06', '07', '17', '18', '19', 'EVENING', 'SLOT_17_19']):
            return 'EVENING'
        return ts if ts in {'MORNING', 'AFTERNOON', 'EVENING'} else 'MORNING'

    @staticmethod
    def reschedule_booking(
        booking_id: str,
        new_date_str: str,
        new_time_slot: str,
        changed_by_user_id: int,
        reason: str = None,
    ) -> tuple[bool, dict | str]:
        """Reschedules an active pre-repair booking while preventing slot collisions."""
        booking = db.session.get(Booking, booking_id)
        if not booking:
            return False, f"Booking '{booking_id}' not found"

        reschedulable_statuses = {'BOOKED', 'ACCEPTED', 'ON_THE_WAY', 'ESTIMATE_GIVEN', 'WAITING_FOR_APPROVAL'}
        if booking.status not in reschedulable_statuses:
            return False, f"Booking in status '{booking.status}' cannot be rescheduled."

        try:
            new_date = datetime.strptime(str(new_date_str), '%Y-%m-%d').date()
        except ValueError:
            return False, "Invalid booking date format. Use YYYY-MM-DD."

        if new_date < date.today():
            return False, "Rescheduled date cannot be in the past."

        normalized_slot = BookingService._normalize_time_slot(new_time_slot)
        conflict = Booking.query.filter(
            Booking.id != booking.id,
            Booking.technician_id == booking.technician_id,
            Booking.booking_date == new_date,
            Booking.time_slot == normalized_slot,
            Booking.status.notin_(['CANCELLED', 'COMPLETED', 'REPAIR_DEFERRED']),
        ).first()
        if conflict:
            return False, f"Technician is already booked on {new_date} ({normalized_slot}). Please choose another slot."

        old_date_str = booking.booking_date.isoformat() if booking.booking_date else ''
        old_slot = booking.time_slot

        SchedulerService.release_slot(booking.technician_id, old_date_str, old_slot, booking_id=booking.id)
        reserved, reserve_msg = SchedulerService.reserve_slot(
            technician_id=booking.technician_id,
            slot_date=new_date.isoformat(),
            time_slot=normalized_slot,
            booking_id=booking.id,
            locality=booking.customer_area or 'Benz Circle',
        )
        if not reserved:
            return False, reserve_msg

        booking.booking_date = new_date
        booking.time_slot = normalized_slot
        history = BookingStatusHistory(
            booking_id=booking.id,
            from_status=booking.status,
            to_status=booking.status,
            changed_by_user_id=changed_by_user_id,
            notes=f"Rescheduled from {old_date_str} ({old_slot}) to {new_date.isoformat()} ({normalized_slot}). {reason or ''}".strip(),
        )
        db.session.add(history)
        db.session.commit()

        if booking.technician and booking.technician.user_id:
            NotificationService.send_notification(
                user_id=booking.technician.user_id,
                title=f"Booking #{booking.id} Rescheduled",
                message=f"Visit moved to {new_date.isoformat()} ({normalized_slot}).",
                notification_type="BOOKING_RESCHEDULED",
                link_url="/technician/requests.html",
            )
        if booking.customer and booking.customer.user_id:
            NotificationService.send_notification(
                user_id=booking.customer.user_id,
                title=f"Visit Rescheduled #{booking.id}",
                message=f"Your appointment is confirmed for {new_date.isoformat()} ({normalized_slot}). Fee remains ₹0.",
                notification_type="BOOKING_RESCHEDULED",
                link_url=f"/customer/track-booking.html?id={booking.id}",
            )

        return True, booking.to_dict()

    @staticmethod
    def cancel_booking(
        booking_id: str,
        changed_by_user_id: int,
        reason: str = None,
    ) -> tuple[bool, dict | str]:
        """Cancels an active booking and releases its scheduler slot for rebooking."""
        booking = db.session.get(Booking, booking_id)
        if not booking:
            return False, f"Booking '{booking_id}' not found"
        if booking.status in {'COMPLETED', 'CANCELLED'}:
            return False, f"Booking in status '{booking.status}' cannot be cancelled."

        old_date_str = booking.booking_date.isoformat() if booking.booking_date else ''
        old_slot = booking.time_slot

        if reason:
            booking.cancellation_reason = reason
            db.session.flush()

        ok, res = BookingService.transition_status(
            booking_id=booking.id,
            next_status='CANCELLED',
            changed_by_user_id=changed_by_user_id,
            notes=reason or "Cancelled by user",
        )
        if not ok:
            return False, res

        SchedulerService.release_slot(booking.technician_id, old_date_str, old_slot, booking_id=booking.id)
        return True, res

    @staticmethod
    def get_booking_timeline(booking_id: str) -> dict | None:
        """Returns full chronological timeline events for a booking."""
        booking = db.session.get(Booking, booking_id)
        if not booking:
            return None
        events = [
            h.to_dict()
            for h in booking.status_history.order_by(BookingStatusHistory.created_at.asc()).all()
        ]
        return {
            'booking_id': booking.id,
            'status': booking.status,
            'booking_date': booking.booking_date.isoformat() if booking.booking_date else None,
            'time_slot': booking.time_slot,
            'cancellation_reason': booking.cancellation_reason,
            'events': events,
        }
