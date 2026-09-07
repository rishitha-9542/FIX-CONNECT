"""
FIXCONNECT - Technician Earnings Service
Calculates job payouts, inspection fee earnings, and statement history.
"""

from backend.models import Payment, Booking, Technician


class EarningsService:

    PLATFORM_COMMISSION_PERCENT = 10.0

    @classmethod
    def get_technician_earnings(cls, technician_id: int) -> dict:
        """Calculates earnings breakdown for a technician."""
        technician = Technician.query.get(technician_id)
        if not technician:
            return {}

        # Fetch all completed payments associated with this technician's bookings
        payments = Payment.query.join(Booking).filter(
            Booking.technician_id == technician_id,
            Payment.payment_status == 'COMPLETED'
        ).all()

        total_gross = 0.0
        inspection_earnings = 0.0
        repair_earnings = 0.0
        job_records = []

        for p in payments:
            amt = float(p.amount)
            total_gross += amt

            if p.payment_type == 'INSPECTION_ONLY':
                inspection_earnings += amt
            else:
                repair_earnings += amt

            booking = p.booking
            job_records.append({
                'payment_id': p.id,
                'booking_id': p.booking_id,
                'customer_name': booking.customer.name if booking and booking.customer else 'Customer',
                'device_category': booking.device_category if booking else 'Appliance',
                'payment_type': p.payment_type,
                'payment_method': p.payment_method,
                'gross_amount': amt,
                'platform_fee': round(amt * (cls.PLATFORM_COMMISSION_PERCENT / 100.0), 2),
                'net_amount': round(amt * (1.0 - (cls.PLATFORM_COMMISSION_PERCENT / 100.0)), 2),
                'date': p.paid_at.isoformat() if p.paid_at else None,
                'transaction_id': p.transaction_id
            })

        platform_deductions = round(total_gross * (cls.PLATFORM_COMMISSION_PERCENT / 100.0), 2)
        net_earnings = round(total_gross - platform_deductions, 2)

        return {
            'technician_id': technician.id,
            'technician_name': technician.name,
            'completed_jobs': technician.completed_jobs,
            'total_gross_earnings': round(total_gross, 2),
            'inspection_earnings': round(inspection_earnings, 2),
            'repair_earnings': round(repair_earnings, 2),
            'platform_fee_deductions': platform_deductions,
            'net_payout': net_earnings,
            'statement_jobs': job_records
        }
