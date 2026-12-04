"""
FIXCONNECT - Review & Rating Service
Handles multi-criteria 5-star ratings, prevents duplicate reviews, and updates technician metrics.
"""

from backend.extensions import db
from backend.models import Review, Booking, Technician
from backend.services.reliability_service import ReliabilityService


class ReviewService:

    @staticmethod
    def submit_review(customer_id: int, booking_id: str, data: dict) -> tuple[bool, dict | str]:
        """Submits customer feedback and updates technician aggregate rating."""
        booking = db.session.get(Booking, booking_id)
        if not booking:
            return False, f"Booking '{booking_id}' not found"

        if booking.customer_id != customer_id:
            return False, "You are not authorized to review this booking"

        if booking.status != 'COMPLETED':
            return False, "Review can only be submitted for completed repairs"

        existing = Review.query.filter_by(booking_id=booking_id).first()
        if existing:
            return False, "A review for this booking has already been submitted"

        try:
            rating = int(data.get('rating', 5))
            quality = int(data.get('service_quality', 5))
            behavior = int(data.get('behavior', 5))
            timeliness = int(data.get('timeliness', 5))
        except (ValueError, TypeError):
            return False, "Ratings must be integers between 1 and 5"

        for val in [rating, quality, behavior, timeliness]:
            if val < 1 or val > 5:
                return False, "All star ratings must be between 1 and 5"

        review = Review(
            booking_id=booking.id,
            customer_id=customer_id,
            technician_id=booking.technician_id,
            rating=rating,
            service_quality=quality,
            behavior=behavior,
            timeliness=timeliness,
            comment=data.get('comment', '').strip()
        )
        db.session.add(review)
        db.session.flush()

        # Recalculate technician rating average
        tech = db.session.get(Technician, booking.technician_id)
        if tech:
            all_reviews = Review.query.filter_by(technician_id=tech.id).all()
            if all_reviews:
                avg = sum(r.rating for r in all_reviews) / len(all_reviews)
                tech.rating = round(avg, 2)
                tech.reviews_count = len(all_reviews)

                rel = ReliabilityService.get_or_create_reliability(tech.id)
                rel.rating = tech.rating
                ReliabilityService.recalculate_score(tech.id)

        db.session.commit()
        return True, review.to_dict()

    @staticmethod
    def get_technician_reviews(technician_id: int):
        """Returns all reviews for a technician."""
        reviews = Review.query.filter_by(technician_id=technician_id).order_by(Review.created_at.desc()).all()
        return [r.to_dict() for r in reviews]

    @staticmethod
    def get_customer_review_portfolio(customer_id: int) -> dict:
        """Returns reviews submitted by customer plus completed bookings still eligible for review."""
        submitted = (
            Review.query
            .filter_by(customer_id=customer_id)
            .order_by(Review.created_at.desc())
            .all()
        )
        reviewed_booking_ids = {r.booking_id for r in submitted}
        completed_bookings = (
            Booking.query
            .filter_by(customer_id=customer_id, status='COMPLETED')
            .order_by(Booking.updated_at.desc())
            .all()
        )
        eligible = [
            {
                'booking_id': b.id,
                'technician_id': b.technician_id,
                'technician_name': b.technician.name if b.technician else 'Assigned Pro',
                'device_category': b.device_category,
                'device_brand': b.device_brand,
                'booking_date': b.booking_date.isoformat() if b.booking_date else None,
            }
            for b in completed_bookings
            if b.id not in reviewed_booking_ids
        ]
        reviews_out = []
        for r in submitted:
            item = r.to_dict()
            tech = db.session.get(Technician, r.technician_id) if r.technician_id else None
            booking = db.session.get(Booking, r.booking_id) if r.booking_id else None
            item['technician_name'] = tech.name if tech else 'Technician'
            item['device_category'] = booking.device_category if booking else 'Appliance'
            reviews_out.append(item)

        return {
            'reviews': reviews_out,
            'eligible_bookings': eligible,
        }
