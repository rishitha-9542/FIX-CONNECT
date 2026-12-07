"""
FIXCONNECT - GST & TDS Challans REST Blueprint (/api/tds-challans)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.gst_tds_challans.service import GstTdsChallanService
from backend.domains.gst_tds_challans.validators import TdsChallanError
from backend.middleware.auth_middleware import admin_required, roles_required
from backend.utils.response import api_error, api_success

gst_tds_challans_bp = Blueprint(
    'gst_tds_challans',
    __name__,
    url_prefix='/api/tds-challans',
)


def _handle_gtc_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except TdsChallanError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@gst_tds_challans_bp.route('/overview', methods=['GET'])
@roles_required('ADMIN', 'TECHNICIAN')
@_handle_gtc_errors
def get_overview():
    return api_success(data=GstTdsChallanService.get_overview())


@gst_tds_challans_bp.route('/batches', methods=['POST'])
@admin_required
@_handle_gtc_errors
def create_batch():
    payload = request.get_json(silent=True) or {}
    res = GstTdsChallanService.create_batch(
        fiscal_period=payload.get('fiscal_period', ''),
        section_code=payload.get('section_code', '194C'),
        technician_id=int(payload.get('technician_id', 0)),
        gross_payout_inr=float(payload.get('gross_payout_inr', 0.0)),
        tds_rate_pct=float(payload.get('tds_rate_pct', 1.0)),
    )
    return api_success(data=res, message=f"TDS batch {res['batch']['batch_ref']} created", status_code=201)


@gst_tds_challans_bp.route('/batches/<int:batch_id>/deposit', methods=['POST'])
@admin_required
@_handle_gtc_errors
def deposit_challan(batch_id):
    payload = request.get_json(silent=True) or {}
    res = GstTdsChallanService.deposit_challan(
        batch_id=batch_id,
        bsr_code=payload.get('bsr_code', ''),
        challan_cin=payload.get('challan_cin', ''),
        quarter_label=payload.get('quarter_label', 'Q3'),
        gstin=payload.get('gstin', '29AAACF1234A1Z5'),
    )
    return api_success(data=res, message='Challan deposited and Form-16A issued', status_code=201)
