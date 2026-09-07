"""
FIXCONNECT - Internal Payment Service
Manages internal simulated payment records and receipts.
STRICTLY ZERO external payment gateways or third-party APIs.
"""

import json
from datetime import datetime, timedelta, date
from backend.extensions import db
from backend.models import Payment, Booking, Estimate, RepairRecord, BookingStatusHistory
from backend.utils.helpers import generate_transaction_id
from backend.services.notification_service import NotificationService


class PaymentService:

    @staticmethod
    def process_internal_payment(booking_id: str, customer_id: int, method: str = 'UPI_SIMULATION') -> tuple[bool, dict | str]:
        """
        Records internal payment simulation:
        - If booking is in REPAIR_APPROVED or REPAIR_IN_PROGRESS: charges full estimate amount.
        - If booking is in REPAIR_DEFERRED: charges ONLY ₹199 inspection fee.
        """
        booking = Booking.query.get(booking_id)
        if not booking:
            return False, f"Booking '{booking_id}' not found"

        if booking.customer_id != customer_id:
            return False, "You are not authorized to pay for this booking"

        estimate = Estimate.query.filter_by(booking_id=booking_id).first()

        # Determine amount and type based on booking state
        if booking.status in ['CUSTOMER_DEFERRED', 'REPAIR_DEFERRED']:
            amount = 199.00
            payment_type = 'INSPECTION_ONLY'
        elif booking.status in ['REPAIR_APPROVED', 'REPAIR_IN_PROGRESS', 'COMPLETED', 'ESTIMATE_GIVEN']:
            if not estimate:
                return False, "No estimate found for this booking"
            amount = float(estimate.total_amount)
            payment_type = 'FULL_REPAIR'
        else:
            return False, f"Payment is not applicable for booking in status '{booking.status}'"

        tx_id = generate_transaction_id()

        # Receipt metadata
        receipt_meta = {
            'booking_id': booking.id,
            'customer_name': booking.customer.name if booking.customer else 'Customer',
            'technician_name': booking.technician.name if booking.technician else 'Technician',
            'device_category': booking.device_category,
            'amount_paid': amount,
            'payment_type': payment_type,
            'payment_method': method,
            'transaction_id': tx_id,
            'paid_at': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC'),
            'warranty_coverage_days': 30 if payment_type == 'FULL_REPAIR' else 0
        }

        payment = Payment(
            booking_id=booking.id,
            customer_id=customer_id,
            amount=amount,
            payment_type=payment_type,
            payment_method=method if method in ['CASH', 'UPI_SIMULATION', 'CARD_SIMULATION'] else 'UPI_SIMULATION',
            payment_status='COMPLETED',
            transaction_id=tx_id,
            receipt_data=json.dumps(receipt_meta),
            paid_at=datetime.utcnow()
        )
        db.session.add(payment)

        # If full repair payment, mark booking COMPLETED and register 30-day warranty
        if payment_type == 'FULL_REPAIR':
            booking.status = 'COMPLETED'
            history = BookingStatusHistory(
                booking_id=booking.id,
                from_status='REPAIR_IN_PROGRESS',
                to_status='COMPLETED',
                changed_by_user_id=booking.customer.user_id if booking.customer else None,
                notes=f"Payment of ₹{amount:,.2f} recorded ({method}). Repair marked completed with 30-day warranty."
            )
            db.session.add(history)

            # Register 30-day warranty repair record
            completed_date = datetime.utcnow()
            warranty_expiry = date.today() + timedelta(days=30)
            repair_record = RepairRecord(
                booking_id=booking.id,
                customer_id=booking.customer_id,
                technician_id=booking.technician_id,
                device_category=booking.device_category,
                device_model=booking.device_model,
                problem_fixed=booking.problem_description,
                parts_replaced=booking.inspection.required_parts if booking.inspection else 'Replacement parts',
                total_amount=amount,
                completed_at=completed_date,
                warranty_valid_until=warranty_expiry,
                is_repeat_reported=False
            )
            db.session.add(repair_record)

            # Increment technician completed jobs counter
            if booking.technician:
                booking.technician.completed_jobs += 1

        db.session.commit()

        # Send notifications
        if booking.customer:
            NotificationService.send_notification(
                user_id=booking.customer.user_id,
                title=f"Payment Received: ₹{amount:,.2f}",
                message=f"Transaction {tx_id} successful. Receipt is ready.",
                notification_type="PAYMENT_SUCCESS",
                link_url=f"/customer/payments.html?id={booking.id}"
            )
        if booking.technician:
            NotificationService.send_notification(
                user_id=booking.technician.user_id,
                title=f"Payment Settled for #{booking.id}",
                message=f"Customer settled payment of ₹{amount:,.2f} ({payment_type}).",
                notification_type="EARNINGS_UPDATE",
                link_url=f"/technician/earnings.html"
            )

        return True, payment.to_dict()

    @staticmethod
    def get_payment_receipt(transaction_id: str) -> dict | None:
        """Retrieves payment details and receipt payload."""
        payment = Payment.query.filter_by(transaction_id=transaction_id).first()
        if not payment:
            return None
        res = payment.to_dict()
        try:
            res['receipt_details'] = json.loads(payment.receipt_data) if payment.receipt_data else {}
        except Exception:
            res['receipt_details'] = {}
        return res

    @classmethod
    def process_payment(cls, booking_id: str, amount: float = None, payment_mode: str = 'UPI_SIMULATION', transaction_ref: str = None, customer_id: int = None):
        """Processes payment wrapper accepting flexible params."""
        booking = Booking.query.get(booking_id)
        cid = customer_id or (booking.customer_id if booking else 1)
        method = 'UPI_SIMULATION'
        if payment_mode:
            pm = payment_mode.upper()
            if 'CASH' in pm:
                method = 'CASH'
            elif 'CARD' in pm:
                method = 'CARD_SIMULATION'
            else:
                method = 'UPI_SIMULATION'
        return cls.process_internal_payment(booking_id, cid, method)
