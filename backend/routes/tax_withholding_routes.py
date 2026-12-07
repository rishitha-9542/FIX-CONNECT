"""
FIXCONNECT - Statutory Tax Withholding & Form 26Q/16A Reconciliation Routes (/api/tax-withholding)
Exposes PAN/TAN validation, Section 194C/206AA/206AB TDS calculation, booking payout
reconciliation, Form 16A certificates, and Form 26Q challan deposit tracking.
"""

from flask import Blueprint, request, g

from backend.extensions import db
from backend.models import Booking, Technician
from backend.models.tax_withholding import ContractorTaxProfileRecord, TDSWithholdingRecord  # noqa: F401
from backend.services.technician_tax_withholding_service import (
    ContractorEntityType,
    tax_withholding_service,
)
from backend.middleware.auth_middleware import login_required, roles_required
from backend.utils.response import api_success, api_error

tax_withholding_bp = Blueprint('tax_withholding', __name__, url_prefix='/api/tax-withholding')


def _can_access_technician_tax(user, technician_id: int) -> bool:
    if not user:
        return False
    if user.role == 'ADMIN':
        return True
    if user.role == 'TECHNICIAN' and user.technician_profile:
        return user.technician_profile.id == technician_id
    return False


@tax_withholding_bp.route('/profiles', methods=['GET'])
@roles_required('ADMIN')
def list_contractor_tax_profiles():
    """Returns persisted contractor PAN/TDS tax profiles and statutory thresholds."""
    profiles = tax_withholding_service.list_contractor_profiles()
    verified_count = sum(1 for p in profiles if p.get('is_pan_verified'))
    return api_success(data={
        'deductor_tan': tax_withholding_service.DEDUCTOR_TAN,
        'single_bill_threshold': tax_withholding_service.SINGLE_BILL_THRESHOLD,
        'annual_aggregate_threshold': tax_withholding_service.ANNUAL_AGGREGATE_THRESHOLD,
        'verified_pan_count': verified_count,
        'total_contractors': len(profiles),
        'profiles': profiles,
    })


@tax_withholding_bp.route('/profiles', methods=['POST'])
@roles_required('ADMIN')
def register_contractor_tax_profile():
    """Registers or updates a technician contractor's PAN & Section 194C entity classification."""
    data = request.get_json(silent=True) or {}
    try:
        tech_id = int(data.get('technician_id'))
    except (TypeError, ValueError):
        return api_error("Valid integer technician_id is required.", status_code=400)

    full_name = str(data.get('full_name') or '').strip()
    pan_number = str(data.get('pan_number') or data.get('pan') or '').strip().upper()
    entity_raw = str(data.get('entity_type') or 'INDIVIDUAL').strip().upper()
    is_itr_filed = bool(data.get('is_itr_filed_last_year', True))

    if not full_name:
        return api_error("full_name is required.", status_code=400)
    try:
        entity_type = ContractorEntityType(entity_raw)
    except ValueError:
        return api_error(f"Invalid entity_type '{entity_raw}'. Allowed: {[e.value for e in ContractorEntityType]}", status_code=400)

    if data.get('strict_pan', False):
        valid_pan, pan_msg = tax_withholding_service.validate_pan(pan_number)
        if not valid_pan:
            return api_error(pan_msg, status_code=400)

    profile = tax_withholding_service.register_or_update_contractor(
        technician_id=tech_id,
        full_name=full_name,
        pan_number=pan_number,
        entity_type=entity_type,
        is_itr_filed=is_itr_filed,
    )
    return api_success(
        data={
            'technician_id': profile.technician_id,
            'full_name': profile.full_name,
            'pan': profile.pan_number,
            'entity_type': profile.entity_type.value,
            'is_pan_verified': profile.is_pan_verified,
            'is_itr_filed_last_year': profile.is_itr_filed_last_year,
        },
        message="Contractor tax profile saved.",
        status_code=201,
    )


@tax_withholding_bp.route('/simulate', methods=['POST'])
@roles_required('ADMIN')
def simulate_tds_deduction():
    """Non-mutating simulation of statutory Section 194C / 206AA / 206AB TDS rate."""
    data = request.get_json(silent=True) or {}
    try:
        tech_id = int(data.get('technician_id'))
        gross_amount = float(data.get('gross_amount'))
    except (TypeError, ValueError):
        return api_error("technician_id and gross_amount are required numeric fields.", status_code=400)

    if gross_amount <= 0:
        return api_error("gross_amount must be greater than zero.", status_code=400)

    rate_pct, category, reason = tax_withholding_service.determine_tds_rate(tech_id, gross_amount)
    tds_deducted = round((gross_amount * rate_pct) / 100.0, 2)
    net_paid = round(gross_amount - tds_deducted, 2)

    return api_success(data={
        'technician_id': tech_id,
        'gross_amount': round(gross_amount, 2),
        'applicable_tds_rate_pct': rate_pct,
        'tds_amount_deducted': tds_deducted,
        'net_payout_amount': net_paid,
        'tds_section': category.value,
        'determination_reason': reason,
    })


@tax_withholding_bp.route('/deduct', methods=['POST'])
@roles_required('ADMIN')
def record_tds_deduction():
    """Records a statutory TDS withholding deduction in SQLite and updates FY totals."""
    data = request.get_json(silent=True) or {}
    booking_id = str(data.get('booking_id') or '').strip()
    try:
        tech_id = int(data.get('technician_id'))
        gross_amount = float(data.get('gross_amount'))
    except (TypeError, ValueError):
        return api_error("technician_id and gross_amount must be numeric.", status_code=400)

    if not booking_id or gross_amount <= 0:
        return api_error("booking_id and positive gross_amount are required.", status_code=400)

    existing = TDSWithholdingRecord.query.filter_by(technician_id=tech_id, booking_id=booking_id).first()
    if existing is not None:
        return api_error(f"TDS entry already recorded for booking '{booking_id}' and technician #{tech_id}.", status_code=409)

    entry = tax_withholding_service.calculate_payout_withholding(
        technician_id=tech_id,
        booking_id=booking_id,
        gross_amount=gross_amount,
    )
    return api_success(
        data={
            'deduction_id': entry.deduction_id,
            'technician_id': entry.technician_id,
            'booking_id': str(entry.booking_id),
            'gross_amount': entry.gross_amount,
            'applicable_tds_rate_pct': entry.applicable_tds_rate_pct,
            'tds_amount_deducted': entry.tds_amount_deducted,
            'net_payout_amount': entry.net_payout_amount,
            'tds_section': entry.tds_section,
            'challan_period_quarter': entry.challan_period_quarter,
            'assessment_year': entry.assessment_year,
        },
        message="TDS withholding entry recorded.",
        status_code=201,
    )


@tax_withholding_bp.route('/reconcile', methods=['POST'])
@roles_required('ADMIN')
def reconcile_bookings_withholding():
    """
    Reconciles completed DB bookings + approved estimates into Section 194C TDS entries,
    ensuring contractor profiles exist for each technician and skipping already-reconciled bookings.
    """
    completed_bookings = Booking.query.filter(Booking.status == 'COMPLETED').all()
    tax_withholding_service.ensure_profiles_synced_to_db()

    reconciled = []
    skipped = 0
    for booking in completed_bookings:
        if not booking.estimate or float(booking.estimate.labor_cost or 0.0) <= 0:
            skipped += 1
            continue
        tech_id = int(booking.technician_id)
        existing = TDSWithholdingRecord.query.filter_by(technician_id=tech_id, booking_id=booking.id).first()
        if existing is not None:
            skipped += 1
            continue

        if tax_withholding_service._get_effective_profile(tech_id) is None:
            tech = db.session.get(Technician, tech_id)
            tax_withholding_service.register_or_update_contractor(
                technician_id=tech_id,
                full_name=tech.name if tech else f"Technician #{tech_id}",
                pan_number="",
                entity_type=ContractorEntityType.INDIVIDUAL,
                is_itr_filed=True,
            )

        gross_labor = float(booking.estimate.labor_cost or 0.0)
        entry = tax_withholding_service.calculate_payout_withholding(
            technician_id=tech_id,
            booking_id=booking.id,
            gross_amount=gross_labor,
        )
        reconciled.append({
            'booking_id': booking.id,
            'technician_id': tech_id,
            'deduction_id': entry.deduction_id,
            'tds_amount_deducted': entry.tds_amount_deducted,
            'rate_pct': entry.applicable_tds_rate_pct,
        })

    return api_success(
        data={
            'reconciled_count': len(reconciled),
            'skipped_count': skipped,
            'reconciled_entries': reconciled,
        },
        message=f"Reconciled {len(reconciled)} completed booking(s) into Section 194C ledger.",
    )


@tax_withholding_bp.route('/technicians/<int:technician_id>/summary', methods=['GET'])
@login_required
def get_technician_withholding_summary(technician_id):
    """Authorized technician or admin summary of FY payouts and TDS withholdings."""
    if not _can_access_technician_tax(g.current_user, technician_id):
        return api_error("Access forbidden: Unauthorized technician tax record request.", status_code=403)
    summary = tax_withholding_service.get_technician_tax_summary(technician_id)
    if summary.get('error'):
        return api_error(summary['error'], status_code=404)
    return api_success(data=summary)


@tax_withholding_bp.route('/technicians/<int:technician_id>/form16a', methods=['GET'])
@login_required
def get_technician_form_16a(technician_id):
    """Generates quarterly Form 16A TDS certificate for an authorized technician or admin."""
    if not _can_access_technician_tax(g.current_user, technician_id):
        return api_error("Access forbidden: Unauthorized Form 16A certificate request.", status_code=403)
    fy = (request.args.get('financial_year') or '2026-27').strip()
    quarter = (request.args.get('quarter') or 'Q3').strip().upper()
    if quarter not in {'Q1', 'Q2', 'Q3', 'Q4'}:
        return api_error("quarter must be Q1, Q2, Q3, or Q4.", status_code=400)

    cert = tax_withholding_service.generate_form_16a(
        technician_id=technician_id,
        financial_year=fy,
        quarter=quarter,
    )
    return api_success(data={
        'certificate_number': cert.certificate_number,
        'deductor_tan': cert.deductor_tan,
        'deductor_name': cert.deductor_name,
        'deductor_address': cert.deductor_address,
        'deductee_pan': cert.deductee_pan,
        'deductee_name': cert.deductee_name,
        'financial_year': cert.financial_year,
        'assessment_year': cert.assessment_year,
        'quarter': cert.quarter,
        'total_amount_credited': cert.total_amount_credited,
        'total_tax_deducted': cert.total_tax_deducted,
        'total_tax_deposited': cert.total_tax_deposited,
        'quarterly_breakdown': cert.quarterly_breakdown,
        'issued_date': cert.issued_date.isoformat(),
    })


@tax_withholding_bp.route('/form26q', methods=['GET'])
@roles_required('ADMIN')
def get_form_26q_report():
    """Returns quarterly Form 26Q return and challan remittance status."""
    quarter = (request.args.get('quarter') or '').strip().upper() or None
    summary = tax_withholding_service.generate_form_26q_summary(quarter=quarter)
    return api_success(data=summary)


@tax_withholding_bp.route('/form26q/deposit', methods=['POST'])
@roles_required('ADMIN')
def mark_form26q_challan_deposited():
    """Marks pending TDS deductions in Form 26Q as deposited with ITD BSR/Challan serial."""
    data = request.get_json(silent=True) or {}
    bsr_code = str(data.get('bsr_code') or '').strip()
    serial_no = str(data.get('challan_serial_no') or '').strip()
    quarter = str(data.get('quarter') or '').strip().upper()

    if len(bsr_code) != 7 or not bsr_code.isdigit():
        return api_error("bsr_code must be a 7-digit banking BSR code.", status_code=400)
    if not serial_no:
        return api_error("challan_serial_no is required.", status_code=400)

    query = TDSWithholdingRecord.query.filter_by(challan_deposited=False)
    if quarter:
        query = query.filter(TDSWithholdingRecord.challan_period_quarter.contains(quarter))
    rows = query.all()
    if not rows:
        return api_error("No pending TDS entries found to mark deposited.", status_code=404)

    for r in rows:
        r.challan_deposited = True
        r.challan_bsr_code = bsr_code
        r.challan_serial_no = serial_no
    db.session.commit()

    return api_success(
        data={'updated_entries': len(rows), 'bsr_code': bsr_code, 'challan_serial_no': serial_no},
        message=f"Marked {len(rows)} TDS deduction(s) as deposited to NSDL ITD.",
    )
