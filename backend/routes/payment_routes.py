"""
FIXCONNECT - Internal Payment Routes (/api/payments)
Manages simulated internal payments and generates invoice receipts.
ZERO external payment APIs.
"""

from flask import Blueprint, request, g
from backend.extensions import db
from backend.models import Booking, Payment
from backend.models.escrow import EscrowVault, EscrowLedgerEntry  # noqa: F401
from backend.services.payment_service import PaymentService
from backend.services.escrow_payment_gateway_service import escrow_payment_gateway_service
from backend.services.escrow_accounting_ledger import escrow_accounting_ledger
from backend.utils.authz import is_booking_participant
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required, customer_required, roles_required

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


# ---------------------------------------------------------------------------
# Multi-Party Escrow Custody & Double-Entry COA Ledger Endpoints
# ---------------------------------------------------------------------------

def _post_escrow_release_journal(booking_id: str, vault: dict) -> dict:
    """Posts a strictly balanced double-entry COA release entry from EscrowVault."""
    gross = round(float(vault['gross_amount']), 2)
    tech_net = round(float(vault['technician_net_payable']), 2)
    tds = round(float(vault['tds_194c_withheld']), 2)
    gst_total = round(float(vault['gst_collected']), 2)
    cgst = round(gst_total / 2.0, 2)
    sgst = round(gst_total - cgst, 2)
    commission = round(gross - (tech_net + tds + cgst + sgst), 2)

    coa = escrow_accounting_ledger.ACCOUNT_CODES
    return escrow_accounting_ledger.record_journal_entry(
        description=f"Escrow release & GST/TDS settlement for Booking {booking_id}",
        debits=[(coa['ASSET_ESCROW_HOLDINGS'], gross)],
        credits=[
            (coa['LIABILITY_TECHNICIAN_PAYABLE'], tech_net),
            (coa['REVENUE_PLATFORM_COMMISSION'], commission),
            (coa['LIABILITY_GST_OUTPUT_CGST'], cgst),
            (coa['LIABILITY_GST_OUTPUT_SGST'], sgst),
            (coa['LIABILITY_TDS_WITHHELD_194O'], tds),
        ],
        reference_id=f"ESCROW-REL-{booking_id}",
    )


@payment_bp.route('/escrow/vaults', methods=['GET'])
@roles_required('ADMIN')
def list_escrow_vaults():
    """Admin view of all persisted escrow custody vaults and COA trial balance."""
    vaults = escrow_payment_gateway_service.list_vaults()
    trial_balance = escrow_accounting_ledger.get_trial_balance()
    return api_success(data={
        'vaults': vaults,
        'trial_balance': trial_balance,
    })


@payment_bp.route('/escrow/vaults/<booking_id>', methods=['GET'])
@login_required
def get_escrow_vault(booking_id):
    """Returns escrow custody breakdown for an authorized booking participant or admin."""
    booking = db.session.get(Booking, booking_id)
    if booking and not is_booking_participant(g.current_user, booking):
        return api_error("Access forbidden: You are not authorized to view this escrow vault.", status_code=403)

    vault = escrow_payment_gateway_service.get_vault(booking_id)
    if not vault:
        return api_error(f"Escrow vault for booking '{booking_id}' not found", status_code=404)

    if not booking and g.current_user.role != 'ADMIN':
        cust = g.current_user.customer_profile
        tech = g.current_user.technician_profile
        owns_cust = cust and cust.id == vault.get('customer_id')
        owns_tech = tech and tech.id == vault.get('technician_id')
        if not (owns_cust or owns_tech):
            return api_error("Access forbidden: You are not authorized to view this escrow vault.", status_code=403)

    return api_success(data=vault)


@payment_bp.route('/escrow/initiate', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
def initiate_escrow_custody():
    """Locks payment into persisted escrow custody and records double-entry deposit journal."""
    data = request.get_json(silent=True) or {}
    booking_id = str(data.get('booking_id') or '').strip()
    payment_method = str(data.get('payment_method') or 'UPI_SIMULATION').strip()
    if not booking_id:
        return api_error("booking_id is required.", status_code=400)

    booking = db.session.get(Booking, booking_id)
    if not booking:
        return api_error("Booking not found.", status_code=404)
    if g.current_user.role != 'ADMIN' and not is_booking_participant(g.current_user, booking):
        return api_error("Access forbidden: You can only lock escrow for your own booking.", status_code=403)

    existing = escrow_payment_gateway_service.get_vault(booking_id)
    if existing:
        return api_error(f"Escrow vault already exists for booking '{booking_id}'.", status_code=409)

    try:
        gross_amount = float(
            data.get('gross_amount')
            if data.get('gross_amount') is not None
            else (booking.estimate.total_amount if booking.estimate else 0.0)
        )
    except (TypeError, ValueError):
        return api_error("gross_amount must be a valid positive number.", status_code=400)

    if gross_amount <= 0:
        return api_error("gross_amount must be greater than zero.", status_code=400)

    vault = escrow_payment_gateway_service.initiate_escrow_deposit(
        booking_id=booking.id,
        customer_id=booking.customer_id,
        technician_id=booking.technician_id,
        gross_invoice_amount=gross_amount,
        payment_method=payment_method,
    )

    coa = escrow_accounting_ledger.ACCOUNT_CODES
    journal = escrow_accounting_ledger.record_journal_entry(
        description=f"Customer escrow custody deposit for Booking {booking.id}",
        debits=[(coa['ASSET_BANK_RECEIVABLES'], round(gross_amount, 2))],
        credits=[(coa['ASSET_ESCROW_HOLDINGS'], round(gross_amount, 2))],
        reference_id=f"PAY-BK-{booking.id}",
    )
    vault['deposit_journal_id'] = journal.get('entry_id')
    return api_success(data=vault, message="Escrow funds locked in custody vault.", status_code=201)


@payment_bp.route('/escrow/<booking_id>/release', methods=['POST'])
@roles_required('ADMIN', 'TECHNICIAN', 'CUSTOMER')
def release_escrow_payout(booking_id):
    """Releases locked escrow funds upon verifying the 4-digit hashed completion OTP."""
    data = request.get_json(silent=True) or {}
    otp_code = str(data.get('otp') or data.get('completion_otp') or '').strip()
    if len(otp_code) != 4 or not otp_code.isdigit():
        return api_error("A valid 4-digit numeric handshake OTP is required.", status_code=400)

    booking = db.session.get(Booking, booking_id)
    if booking and not is_booking_participant(g.current_user, booking):
        return api_error("Access forbidden: You are not authorized to release this escrow.", status_code=403)

    vault_before = escrow_payment_gateway_service.get_vault(booking_id)
    if not vault_before:
        return api_error(f"Escrow vault for booking '{booking_id}' not found", status_code=404)

    res = escrow_payment_gateway_service.release_escrow_to_technician(booking_id, completion_otp=otp_code)
    if not res.get('success'):
        status = 409 if 'dispute hold' in res.get('error', '').lower() else 400
        return api_error(res.get('error', 'Escrow release failed'), status_code=status)

    journal = _post_escrow_release_journal(booking_id, vault_before)
    res['ledger_entry_id'] = journal.get('entry_id')
    return api_success(data=res, message="OTP handshake verified and escrow payout settled.")


@payment_bp.route('/escrow/<booking_id>/dispute-hold', methods=['POST'])
@roles_required('ADMIN', 'CUSTOMER')
def toggle_escrow_dispute_hold(booking_id):
    """Places or clears a dispute freeze on locked escrow custody."""
    data = request.get_json(silent=True) or {}
    hold = bool(data.get('hold', True))
    reason = str(data.get('reason') or '').strip()

    if not hold and g.current_user.role != 'ADMIN':
        return api_error("Only an administrator can lift an active escrow dispute hold.", status_code=403)

    booking = db.session.get(Booking, booking_id)
    if booking and g.current_user.role != 'ADMIN' and not is_booking_participant(g.current_user, booking):
        return api_error("Access forbidden: You cannot dispute another customer's escrow vault.", status_code=403)

    res = escrow_payment_gateway_service.set_dispute_hold(booking_id, hold=hold, reason=reason)
    if not res.get('success'):
        status = 404 if 'not found' in res.get('error', '').lower() else 400
        return api_error(res.get('error', 'Failed to update dispute hold'), status_code=status)
    return api_success(data=res, message="Escrow dispute hold updated.")


@payment_bp.route('/escrow/<booking_id>/refund', methods=['POST'])
@roles_required('ADMIN')
def refund_escrow_to_customer(booking_id):
    """Admin refund of locked escrow funds back to customer with COA ledger reversal."""
    data = request.get_json(silent=True) or {}
    reason = str(data.get('reason') or 'Approved customer refund').strip()

    res = escrow_payment_gateway_service.process_customer_refund(booking_id, refund_reason=reason)
    if not res.get('success'):
        status = 404 if 'not found' in res.get('error', '').lower() else 400
        return api_error(res.get('error', 'Escrow refund failed'), status_code=status)

    journal = escrow_accounting_ledger.execute_dispute_refund_from_escrow(
        booking_id=booking_id,
        refund_amount=float(res['refunded_amount']),
    )
    res['ledger_entry_id'] = journal.get('entry_id')
    return api_success(data=res, message="Escrow refund processed and journalized.")


@payment_bp.route('/escrow/ledger', methods=['GET'])
@roles_required('ADMIN')
def get_escrow_general_ledger():
    """Returns persisted double-entry escrow ledger entries and COA trial balance."""
    return api_success(data={
        'entries': escrow_accounting_ledger.list_journal_entries(),
        'trial_balance': escrow_accounting_ledger.get_trial_balance(),
    })
