"""
FIXCONNECT - Internal Payment Routes (/api/payments)
Manages simulated internal payments and generates invoice receipts.
ZERO external payment APIs.
"""

from flask import Blueprint, request, g
from backend.extensions import db
from backend.services.payment_service import PaymentService
from backend.models import Booking, Payment
from backend.utils.authz import is_booking_participant
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required, customer_required

payment_bp = Blueprint('payments', __name__, url_prefix='/api/payments')


@payment_bp.route('', methods=['POST'])
@customer_required
def make_payment():
    customer = g.current_user.customer_profile
    if not customer:
        return api_error("Customer profile not found", status_code=404)

    data = request.get_json() or {}
    booking_id = data.get('booking_id')
    method = data.get('payment_method', 'UPI_SIMULATION')

    if not booking_id:
        return api_error("Booking ID is required", status_code=400)

    success, result = PaymentService.process_internal_payment(booking_id, customer.id, method)
    if not success:
        return api_error(message=result, status_code=400)

    return api_success(data=result, message="Internal payment recorded successfully", status_code=201)


@payment_bp.route('/<transaction_id>', methods=['GET'])
@login_required
def get_receipt(transaction_id):
    payment = Payment.query.filter_by(transaction_id=transaction_id).first()
    if not payment:
        return api_error("Transaction not found", status_code=404)
    if not is_booking_participant(g.current_user, payment.booking_id):
        return api_error("Access forbidden: You are not authorized to view this receipt.", status_code=403)
    receipt = PaymentService.get_payment_receipt(transaction_id)
    return api_success(data=receipt)


@payment_bp.route('/booking/<booking_id>', methods=['GET'])
@login_required
def get_booking_payments(booking_id):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return api_error("Booking not found", status_code=404)
    if not is_booking_participant(g.current_user, booking):
        return api_error("Access forbidden: You are not authorized to view these payments.", status_code=403)
    payments = Payment.query.filter_by(booking_id=booking_id).all()
    return api_success(data=[p.to_dict() for p in payments])
