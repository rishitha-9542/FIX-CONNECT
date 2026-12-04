"""
FIXCONNECT - Finance Reconciliation REST Blueprint (/api/finance-recon)
"""

from functools import wraps
from flask import Blueprint, Response, g, request

from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success
from backend.domains.finance_reconciliation.models import BankStatementMatch
from backend.domains.finance_reconciliation.service import FinanceReconciliationService
from backend.domains.finance_reconciliation.validators import FinanceReconError

finance_recon_bp = Blueprint('finance_recon', __name__, url_prefix='/api/finance-recon')


def _handle_recon_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except FinanceReconError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@finance_recon_bp.route('/notes', methods=['POST'])
@admin_required
@_handle_recon_errors
def issue_note():
    note = FinanceReconciliationService.issue_note(request.get_json(silent=True) or {}, actor_user_id=g.current_user.id)
    return api_success(data=note, message=f"{note['note_type']} {note['note_number']} issued", status_code=201)


@finance_recon_bp.route('/notes', methods=['GET'])
@admin_required
@_handle_recon_errors
def list_notes():
    rows = FinanceReconciliationService.list_notes(note_type=request.args.get('note_type'))
    return api_success(data={'notes': rows, 'count': len(rows)})


@finance_recon_bp.route('/refund-batches', methods=['POST'])
@admin_required
@_handle_recon_errors
def create_refund_batch():
    batch = FinanceReconciliationService.create_refund_batch(request.get_json(silent=True) or {})
    return api_success(data=batch, message="Refund batch prepared", status_code=201)


@finance_recon_bp.route('/refund-batches', methods=['GET'])
@admin_required
@_handle_recon_errors
def list_refund_batches():
    rows = FinanceReconciliationService.list_refund_batches()
    return api_success(data={'batches': rows, 'count': len(rows)})


@finance_recon_bp.route('/refund-batches/<int:batch_id>/transition', methods=['POST'])
@admin_required
@_handle_recon_errors
def advance_refund_batch(batch_id: int):
    payload = request.get_json(silent=True) or {}
    batch = FinanceReconciliationService.advance_refund_batch(
        batch_id,
        next_status=payload.get('status'),
        bank_utr=payload.get('bank_utr'),
        actor_user_id=g.current_user.id,
    )
    return api_success(data=batch, message=f"Batch moved to {batch['status']}")


@finance_recon_bp.route('/chargebacks', methods=['POST'])
@admin_required
@_handle_recon_errors
def open_chargeback():
    case = FinanceReconciliationService.open_chargeback(request.get_json(silent=True) or {})
    return api_success(data=case, message="Chargeback case opened", status_code=201)


@finance_recon_bp.route('/chargebacks', methods=['GET'])
@admin_required
@_handle_recon_errors
def list_chargebacks():
    rows = FinanceReconciliationService.list_chargebacks()
    return api_success(data={'chargebacks': rows, 'count': len(rows)})


@finance_recon_bp.route('/chargebacks/<int:case_id>/transition', methods=['POST'])
@admin_required
@_handle_recon_errors
def transition_chargeback(case_id: int):
    payload = request.get_json(silent=True) or {}
    case = FinanceReconciliationService.transition_chargeback(
        case_id,
        next_status=payload.get('status'),
        representment_summary=payload.get('representment_summary'),
    )
    return api_success(data=case, message=f"Chargeback {case['status']}")


@finance_recon_bp.route('/bank-matches', methods=['POST'])
@admin_required
@_handle_recon_errors
def match_bank_statement():
    row = FinanceReconciliationService.match_bank_statement(request.get_json(silent=True) or {}, actor_user_id=g.current_user.id)
    return api_success(data=row, message=f"Statement classified as {row['match_status']}", status_code=201)


@finance_recon_bp.route('/bank-matches', methods=['GET'])
@admin_required
@_handle_recon_errors
def list_bank_matches():
    rows = [m.to_dict() for m in BankStatementMatch.query.order_by(BankStatementMatch.id.desc()).all()]
    return api_success(data={'matches': rows, 'count': len(rows)})


@finance_recon_bp.route('/gstr3b/summary', methods=['GET'])
@admin_required
@_handle_recon_errors
def gstr3b_summary():
    res = FinanceReconciliationService.gstr3b_summary(
        gross_output_gst_raw=request.args.get('gross_output_gst', '0.00'),
        eligible_itc_raw=request.args.get('eligible_purchase_itc', '0.00'),
    )
    return api_success(data=res)


@finance_recon_bp.route('/bank-matches.csv', methods=['GET'])
@admin_required
@_handle_recon_errors
def export_csv():
    return Response(
        FinanceReconciliationService.export_bank_matches_csv(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename="bank_reconciliation.csv"'},
    )
