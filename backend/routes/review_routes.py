"""
FIXCONNECT - Review & Rating Routes (/api/reviews)
Allows customers to submit 5-star multi-criteria ratings and view technician reviews.
"""

from flask import Blueprint, request, g
from backend.services.review_service import ReviewService
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import customer_required

review_bp = Blueprint('reviews', __name__, url_prefix='/api/reviews')


@review_bp.route('', methods=['POST'])
@customer_required
def submit_review():
    customer = g.current_user.customer_profile
    if not customer:
        return api_error("Customer profile not found", status_code=404)

    data = request.get_json() or {}
    booking_id = data.get('booking_id')
    if not booking_id:
        return api_error("Booking ID is required", status_code=400)

    success, result = ReviewService.submit_review(customer.id, booking_id, data)
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message="Review submitted successfully", status_code=201)


@review_bp.route('/technician/<int:tech_id>', methods=['GET'])
def get_technician_reviews(tech_id):
    reviews = ReviewService.get_technician_reviews(tech_id)
    return api_success(data=reviews)


@review_bp.route('/my-reviews', methods=['GET'])
@customer_required
def get_my_reviews():
    customer = g.current_user.customer_profile
    if not customer:
        return api_error("Customer profile not found", status_code=404)
    portfolio = ReviewService.get_customer_review_portfolio(customer.id)
    return api_success(data=portfolio)
