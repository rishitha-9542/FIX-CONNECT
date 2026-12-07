"""
FIXCONNECT - B2C Invoices REST Blueprint (/api/b2c-invoices)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.b2c_invoices.service import B2cInvoiceService
from backend.domains.b2c_invoices.validators import InvoiceDomainError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

b2c_invoices_bp = Blueprint(
    'b2c_invoices',
    __name__,
    url_prefix='/api/b2c-invoices',
)


def _handle_inv_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except InvoiceDomainError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@b2c_invoices_bp.route('/overview', methods=['GET'])
@login_required
@_handle_inv_errors
def get_overview():
    return api_success(data=B2cInvoiceService.get_overview())


@b2c_invoices_bp.route('/generate', methods=['POST'])
@login_required
@_handle_inv_errors
def generate_invoice():
    payload = request.get_json(silent=True) or {}
    res = B2cInvoiceService.generate_invoice(
        booking_id=int(payload.get('booking_id', 0)),
        customer_id=int(payload.get('customer_id', 0)),
        state_code=payload.get('place_of_supply_state', 'KA'),
        lines=payload.get('lines') or [],
    )
    return api_success(data=res, message=f"Invoice {res['invoice']['invoice_number']} issued", status_code=201)


@b2c_invoices_bp.route('/<int:invoice_id>/credit-note', methods=['POST'])
@admin_required
@_handle_inv_errors
def issue_credit_note(invoice_id):
    payload = request.get_json(silent=True) or {}
    res = B2cInvoiceService.issue_credit_note(
        invoice_id=invoice_id,
        refund_amount_inr=float(payload.get('refund_amount_inr', 0.0)),
        reason=payload.get('reason', 'Customer adjustment'),
    )
    return api_success(data=res, message="Credit note issued", status_code=201)


@b2c_invoices_bp.route('/<int:invoice_id>/send', methods=['POST'])
@login_required
@_handle_inv_errors
def dispatch_invoice(invoice_id):
    payload = request.get_json(silent=True) or {}
    res = B2cInvoiceService.dispatch_invoice(
        invoice_id=invoice_id,
        channel=payload.get('channel', 'EMAIL'),
        recipient=payload.get('recipient', ''),
    )
    return api_success(data=res, message="Invoice sent", status_code=201)
