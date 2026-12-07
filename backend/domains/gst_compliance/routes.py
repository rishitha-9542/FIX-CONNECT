"""
FIXCONNECT - GST Compliance & GSTR-1 Ledger REST Blueprint (/api/gst-compliance)
"""

from functools import wraps
from flask import Blueprint, Response, g, request

from backend.domains.gst_compliance.service import GstComplianceService
from backend.domains.gst_compliance.validators import GstComplianceError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

gst_compliance_bp = Blueprint(
    'gst_compliance',
    __name__,
    url_prefix='/api/gst-compliance',
)


def _handle_gc_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except GstComplianceError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@gst_compliance_bp.route('/overview', methods=['GET'])
@admin_required
@_handle_gc_errors
def get_overview():
    period = request.args.get('filing_period') or '2026-12'
    return api_success(data=GstComplianceService.get_compliance_overview(period))


@gst_compliance_bp.route('/catalog', methods=['GET'])
@login_required
@_handle_gc_errors
def list_hsn_sac_catalog():
    rows = GstComplianceService.list_catalog()
    return api_success(data={'catalog': rows, 'total': len(rows)})


@gst_compliance_bp.route('/catalog', methods=['POST'])
@admin_required
@_handle_gc_errors
def upsert_hsn_sac_catalog():
    payload = request.get_json(silent=True) or {}
    res = GstComplianceService.upsert_hsn_sac(payload)
    return api_success(data=res, message=f"HSN/SAC {res['code']} saved", status_code=201)


@gst_compliance_bp.route('/invoices', methods=['GET'])
@admin_required
@_handle_gc_errors
def list_invoices():
    rows = GstComplianceService.list_invoices(
        filing_period=request.args.get('filing_period'),
        status=request.args.get('status'),
    )
    return api_success(data={'invoices': rows, 'total': len(rows)})


@gst_compliance_bp.route('/invoices', methods=['POST'])
@admin_required
@_handle_gc_errors
def issue_tax_invoice():
    payload = request.get_json(silent=True) or {}
    res = GstComplianceService.issue_tax_invoice(payload)
    return api_success(data=res, message=f"E-Invoice {res['invoice_number']} issued", status_code=201)


@gst_compliance_bp.route('/invoices/<int:invoice_id>/cancel', methods=['POST'])
@admin_required
@_handle_gc_errors
def cancel_tax_invoice(invoice_id):
    res = GstComplianceService.cancel_tax_invoice(invoice_id)
    return api_success(data=res, message="Tax invoice cancelled")


@gst_compliance_bp.route('/gstr1/compile', methods=['POST'])
@admin_required
@_handle_gc_errors
def compile_gstr1_batch():
    payload = request.get_json(silent=True) or {}
    period = payload.get('filing_period') or '2026-12'
    res = GstComplianceService.compile_gstr1_batch(period, user_id=g.current_user.id)
    return api_success(data=res, message=f"GSTR-1 batch {res['batch_ref']} compiled", status_code=201)


@gst_compliance_bp.route('/itc-adjustments', methods=['POST'])
@admin_required
@_handle_gc_errors
def claim_itc():
    payload = request.get_json(silent=True) or {}
    res = GstComplianceService.claim_itc_credit(payload)
    return api_success(data=res, message="ITC credit claimed", status_code=201)


@gst_compliance_bp.route('/export.csv', methods=['GET'])
@admin_required
@_handle_gc_errors
def export_gstr1_csv():
    csv_text = GstComplianceService.export_gstr1_csv(filing_period=request.args.get('filing_period'))
    return Response(
        csv_text,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename="fixconnect_gstr1_invoices.csv"'},
    )
