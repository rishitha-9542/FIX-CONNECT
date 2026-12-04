"""
FIXCONNECT - Transparent Pricing, Quotation & Statutory GST Invoice Routes (/api/pricing)
Wires PricingCalculatorService, DynamicPricingEngine, and TaxAccountingService
to REST API endpoints and database Booking / Estimate / Payment records.
"""

from datetime import datetime, timezone
from flask import Blueprint, request, g

from backend.extensions import db
from backend.models import Booking, Estimate
from backend.services.pricing_calculator_service import pricing_calculator_service
from backend.services.dynamic_pricing_engine import dynamic_pricing_engine
from backend.services.tax_accounting_service import TaxAccountingService
from backend.middleware.auth_middleware import login_required, roles_required
from backend.utils.response import api_success, api_error

pricing_bp = Blueprint('pricing', __name__, url_prefix='/api/pricing')

SETTLED_BOOKING_STATUSES = {'COMPLETED', 'CUSTOMER_DEFERRED', 'REPAIR_DEFERRED'}
WARRANTY_ELIGIBLE_STATUSES = {'COMPLETED'}


def _format_task_title(code: str) -> str:
    """Converts canonical rate-card keys into readable customer-facing labels."""
    return code.replace('_', ' ').title()


def _is_authorized_for_booking(user, booking: Booking) -> bool:
    """Authorizes only booking customer, assigned technician, or platform admin."""
    if not user or not booking:
        return False
    if user.role == 'ADMIN':
        return True
    if booking.customer and booking.customer.user_id == user.id:
        return True
    if booking.technician and booking.technician.user_id == user.id:
        return True
    return False


def _resolve_task_entry(category_hint: str, raw_task) -> tuple:
    """
    Resolves a task item (code string or dict) against server-authoritative
    PricingCalculatorService.LABOR_RATE_CARDS rates.
    """
    if isinstance(raw_task, str):
        code = raw_task.strip().upper()
        req_cat = (category_hint or 'AIR_CONDITIONER').strip().upper()
    elif isinstance(raw_task, dict):
        code = str(raw_task.get('code') or raw_task.get('repair_code') or '').strip().upper()
        req_cat = str(raw_task.get('category') or category_hint or 'AIR_CONDITIONER').strip().upper()
    else:
        return None, None

    if not code:
        return None, None

    card = pricing_calculator_service.LABOR_RATE_CARDS.get(req_cat, {})
    if code in card:
        return (req_cat, code), card[code]

    for cat_key, items in pricing_calculator_service.LABOR_RATE_CARDS.items():
        if code in items:
            return (cat_key, code), items[code]

    return (req_cat, code), None


def _compute_booking_financial_inputs(booking: Booking) -> tuple:
    """
    Extracts authoritative labor, parts, inspection fee, deferral state, and line items
    from persisted Booking, Estimate, and Payment database records.
    """
    estimate = booking.estimate
    is_deferred = booking.status in ('CUSTOMER_DEFERRED', 'REPAIR_DEFERRED') or (
        estimate is not None and estimate.decision == 'DEFERRED'
    )

    if estimate is not None:
        labor_amount = float(estimate.labor_cost or 0.0)
        parts_amount = float(estimate.parts_cost or 0.0)
        inspection_fee = float(estimate.inspection_fee or booking.inspection_fee or 199.0)
        line_items = [
            {
                'item_type': item.item_type,
                'desc': item.description,
                'qty': int(item.quantity or 1),
                'rate': float(item.unit_price or 0.0),
                'amount': float(item.total_price or 0.0),
            }
            for item in estimate.items.all()
        ]
    else:
        labor_amount = 0.0
        parts_amount = 0.0
        inspection_fee = float(booking.inspection_fee or 199.0)
        line_items = []

    if is_deferred and not line_items:
        line_items = [
            {
                'item_type': 'INSPECTION',
                'desc': 'Doorstep Diagnostic Inspection Fee (Deferred Repair)',
                'qty': 1,
                'rate': inspection_fee,
                'amount': inspection_fee,
            }
        ]
    elif not line_items:
        if parts_amount > 0:
            line_items.append({
                'item_type': 'PART',
                'desc': 'OEM Spare Parts & Consumables',
                'qty': 1,
                'rate': parts_amount,
                'amount': parts_amount,
            })
        if labor_amount > 0:
            line_items.append({
                'item_type': 'LABOR',
                'desc': f"{booking.device_category or 'Appliance'} Diagnostic & Repair Labor (SAC 998717)",
                'qty': 1,
                'rate': labor_amount,
                'amount': labor_amount,
            })

    return labor_amount, parts_amount, inspection_fee, is_deferred, line_items


def _sync_settled_bookings_to_ledger() -> int:
    """Idempotently hydrates TaxAccountingService journal from persisted DB bookings."""
    synced_count = 0
    bookings = Booking.query.filter(Booking.status.in_(SETTLED_BOOKING_STATUSES)).all()
    for booking in bookings:
        if TaxAccountingService.has_journal_for_booking(booking.id):
            continue
        labor_amt, parts_amt, insp_fee, is_deferred, _ = _compute_booking_financial_inputs(booking)
        if not is_deferred and labor_amt <= 0 and parts_amt <= 0:
            continue
        breakdown = TaxAccountingService.calculate_invoice_breakdown(
            labor_amount=labor_amt,
            parts_amount=parts_amt,
            is_deferred_inspection_only=is_deferred,
            inspection_fee=insp_fee,
            customer_state_code=TaxAccountingService.DEFAULT_STATE_CODE,
        )
        _, created = TaxAccountingService.ensure_booking_journal(booking.id, breakdown)
        if created:
            synced_count += 1
    return synced_count


@pricing_bp.route('/rate-cards', methods=['GET'])
def get_rate_cards():
    """Returns statutory SAC 998717 labor rate cards and refrigerant rates."""
    category_filter = (request.args.get('category') or '').strip().upper()
    search_term = (request.args.get('q') or '').strip().lower()

    if category_filter and category_filter not in pricing_calculator_service.LABOR_RATE_CARDS:
        return api_error(
            f"Unknown appliance category '{category_filter}'.",
            status_code=400,
        )

    categories_to_return = (
        [category_filter]
        if category_filter
        else list(pricing_calculator_service.LABOR_RATE_CARDS.keys())
    )

    rate_cards = {}
    total_services = 0
    for cat in categories_to_return:
        tasks = pricing_calculator_service.LABOR_RATE_CARDS[cat]
        formatted = []
        for code, info in tasks.items():
            title = _format_task_title(code)
            desc = info['description']
            if search_term and search_term not in title.lower() and search_term not in desc.lower() and search_term not in code.lower():
                continue
            formatted.append({
                'code': code,
                'name': title,
                'labor': info['labor'],
                'time_mins': info['time_mins'],
                'time': f"{info['time_mins']} mins",
                'description': desc,
                'desc': desc,
            })
        rate_cards[cat] = formatted
        total_services += len(formatted)

    return api_success(data={
        'sac_code': pricing_calculator_service.SAC_CODE,
        'gst_rate_percent': round(pricing_calculator_service.GST_RATE * 100, 2),
        'standard_diagnostic_fee': pricing_calculator_service.STANDARD_DIAGNOSTIC_FEE,
        'currency': 'INR',
        'state_jurisdiction': 'Andhra Pradesh (37)',
        'categories': list(pricing_calculator_service.LABOR_RATE_CARDS.keys()),
        'total_services': total_services,
        'rate_cards': rate_cards,
        'refrigerant_per_gram': pricing_calculator_service.REFRIGERANT_PER_GRAM,
    })


@pricing_bp.route('/quote', methods=['POST'])
def compute_instant_quote():
    """
    Computes an itemized GST-compliant customer quotation using
    PricingCalculatorService and DynamicPricingEngine (capped at 1.35x, Rs 0 under 30-day warranty).
    """
    data = request.get_json(silent=True) or {}
    category = str(data.get('appliance_type') or data.get('category') or 'AIR_CONDITIONER').strip().upper()
    is_warranty_revisit = bool(data.get('is_warranty_revisit', False))
    apply_dynamic_surge = bool(data.get('apply_dynamic_surge', False))

    try:
        parts_cost = float(data.get('parts_cost') or 0.0)
        refrigerant_grams = float(data.get('refrigerant_grams') or 0.0)
        active_bookings = int(data.get('active_bookings_in_ward') or 0)
        available_techs = int(data.get('available_technicians_in_ward') if data.get('available_technicians_in_ward') is not None else 1)
    except (TypeError, ValueError):
        return api_error("Numeric pricing parameters must be valid numbers.", status_code=400)

    if parts_cost < 0 or refrigerant_grams < 0 or active_bookings < 0 or available_techs < 0:
        return api_error("Pricing quantities and costs cannot be negative.", status_code=400)

    booking_hour = data.get('booking_hour')
    request_dt = None
    if booking_hour is not None:
        try:
            hour_int = int(booking_hour)
            if not (0 <= hour_int <= 23):
                raise ValueError('out of range')
            now_dt = datetime.now()
            request_dt = now_dt.replace(hour=hour_int, minute=0, second=0, microsecond=0)
        except (TypeError, ValueError):
            return api_error("booking_hour must be an integer between 0 and 23.", status_code=400)

    target_dt = None
    if data.get('target_date'):
        try:
            target_dt = datetime.fromisoformat(str(data['target_date']).replace('Z', '+00:00'))
        except ValueError:
            return api_error("target_date must be a valid ISO date/datetime string.", status_code=400)

    raw_tasks = data.get('tasks')
    repair_code = str(data.get('repair_code') or '').strip().upper()
    refrigerant_gas = data.get('refrigerant_type') or data.get('refrigerant_gas')

    selected_items = []
    if isinstance(raw_tasks, list):
        for entry in raw_tasks:
            resolved_key, info = _resolve_task_entry(category, entry)
            if resolved_key is None:
                continue
            resolved_cat, resolved_code = resolved_key
            if info is None:
                return api_error(f"Unknown repair task code '{resolved_code}'.", status_code=400)
            selected_items.append({
                'category': resolved_cat,
                'code': resolved_code,
                'name': _format_task_title(resolved_code),
                'labor': float(info['labor']),
                'time_mins': int(info['time_mins']),
                'description': info['description'],
            })
    elif repair_code:
        resolved_key, info = _resolve_task_entry(category, repair_code)
        if info is None:
            return api_error(f"Unknown repair code '{repair_code}'.", status_code=400)
        selected_items.append({
            'category': resolved_key[0],
            'code': resolved_key[1],
            'name': _format_task_title(resolved_key[1]),
            'labor': float(info['labor']),
            'time_mins': int(info['time_mins']),
            'description': info['description'],
        })

    if not selected_items and parts_cost <= 0 and refrigerant_grams <= 0:
        return api_success(data={
            'category': category,
            'sac_code': pricing_calculator_service.SAC_CODE,
            'is_warranty_revisit': is_warranty_revisit,
            'selected_items': [],
            'estimated_duration_minutes': 0,
            'surge_details': None,
            'night_surge_details': None,
            'refrigerant_details': None,
            'breakdown': {
                'base_labor_charges': 0.0,
                'labor_charges': 0.0,
                'dynamic_surge_amount': 0.0,
                'night_emergency_surge': 0.0,
                'diagnostic_visit_fee': 0.0,
                'parts_materials_cost': 0.0,
                'refrigerant_gas_cost': 0.0,
                'subtotal_taxable': 0.0,
                'cgst_9_percent': 0.0,
                'sgst_9_percent': 0.0,
                'total_gst_18_percent': 0.0,
                'grand_total': 0.0,
            },
            'notes': (
                "30-Day FixConnect Guarantee Applied: 100% Free Labor & Zero Diagnostic Visit Fee"
                if is_warranty_revisit else
                "Select one or more tasks to calculate a transparent GST quotation."
            ),
        })

    base_labor_total = round(sum(item['labor'] for item in selected_items), 2)
    est_duration_mins = sum(item['time_mins'] for item in selected_items)

    # Single-item direct service quotation path ensures exact parity with PricingCalculatorService
    if len(selected_items) == 1 and not apply_dynamic_surge:
        base_quote = pricing_calculator_service.compute_service_quotation(
            category=selected_items[0]['category'],
            repair_code=selected_items[0]['code'],
            parts_cost=parts_cost,
            refrigerant_gas=refrigerant_gas,
            refrigerant_grams=refrigerant_grams,
            is_repeat_warranty_visit=is_warranty_revisit,
            request_dt=request_dt,
        )
        breakdown = base_quote['breakdown']
        breakdown['base_labor_charges'] = base_labor_total
        breakdown['dynamic_surge_amount'] = 0.0
        breakdown['diagnostic_visit_fee'] = 0.0
        return api_success(data={
            'category': base_quote['category'],
            'sac_code': base_quote['sac_code'],
            'is_warranty_revisit': base_quote['is_warranty_revisit'],
            'selected_items': selected_items,
            'estimated_duration_minutes': base_quote['estimated_duration_minutes'],
            'surge_details': None,
            'night_surge_details': base_quote['surge_details'],
            'refrigerant_details': base_quote['refrigerant_details'],
            'breakdown': breakdown,
            'notes': base_quote['notes'],
        })

    # Multi-task or dynamic demand surge quotation
    gas_info = None
    gas_base = 0.0
    if refrigerant_gas and refrigerant_grams > 0:
        gas_info = pricing_calculator_service.calculate_refrigerant_cost(refrigerant_gas, refrigerant_grams)
        gas_base = gas_info['base_cost']

    night_info = pricing_calculator_service.check_night_emergency_surge(request_dt)
    night_surge = 0.0 if is_warranty_revisit else float(night_info['emergency_surcharge'])

    surge_result = None
    dynamic_surge_amount = 0.0
    if is_warranty_revisit:
        adjusted_labor = 0.0
        if apply_dynamic_surge:
            surge_result = dynamic_pricing_engine.compute_adjusted_labor_price(
                base_labor_inr=base_labor_total,
                appliance_type=category,
                current_active_bookings_in_ward=active_bookings,
                available_technicians_in_ward=available_techs,
                is_repeat_warranty=True,
                target_date=target_dt,
            )
        notes = "30-Day FixConnect Guarantee Applied: 100% Free Labor & Zero Diagnostic Visit Fee"
    else:
        if apply_dynamic_surge and base_labor_total > 0:
            surge_result = dynamic_pricing_engine.compute_adjusted_labor_price(
                base_labor_inr=base_labor_total,
                appliance_type=category,
                current_active_bookings_in_ward=active_bookings,
                available_technicians_in_ward=available_techs,
                is_repeat_warranty=False,
                target_date=target_dt,
            )
            adjusted_labor = float(surge_result['final_labor_inr'])
            dynamic_surge_amount = float(surge_result['surge_amount'])
        else:
            adjusted_labor = base_labor_total
        notes = "Standard Transparent Pricing with GST SAC 998717 Compliance"

    taxable_total = round(adjusted_labor + night_surge + parts_cost + gas_base, 2)
    cgst_9 = round(taxable_total * 0.09, 2)
    sgst_9 = round(taxable_total * 0.09, 2)
    total_gst = round(cgst_9 + sgst_9, 2)
    grand_total = round(taxable_total + total_gst, 2)

    return api_success(data={
        'category': category,
        'sac_code': pricing_calculator_service.SAC_CODE,
        'is_warranty_revisit': is_warranty_revisit,
        'selected_items': selected_items,
        'estimated_duration_minutes': est_duration_mins,
        'surge_details': surge_result,
        'night_surge_details': night_info,
        'refrigerant_details': gas_info,
        'breakdown': {
            'base_labor_charges': base_labor_total,
            'labor_charges': adjusted_labor,
            'dynamic_surge_amount': dynamic_surge_amount,
            'night_emergency_surge': night_surge,
            'diagnostic_visit_fee': 0.0,
            'parts_materials_cost': round(parts_cost, 2),
            'refrigerant_gas_cost': round(gas_base, 2),
            'subtotal_taxable': taxable_total,
            'cgst_9_percent': cgst_9,
            'sgst_9_percent': sgst_9,
            'total_gst_18_percent': total_gst,
            'grand_total': grand_total,
        },
        'notes': notes,
    })


@pricing_bp.route('/gst-invoice/<booking_id>', methods=['GET'])
@login_required
def get_booking_gst_invoice(booking_id):
    """Generates an authorized statutory GST Tax Invoice breakdown for a booking."""
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return api_error("Booking not found.", status_code=404)

    if not _is_authorized_for_booking(g.current_user, booking):
        return api_error("Access forbidden: You are not authorized to view this GST invoice.", status_code=403)

    state_code = (request.args.get('state_code') or TaxAccountingService.DEFAULT_STATE_CODE).strip()
    record_ledger = (request.args.get('record_ledger') or '').strip().lower() in ('1', 'true', 'yes')

    labor_amt, parts_amt, insp_fee, is_deferred, line_items = _compute_booking_financial_inputs(booking)

    breakdown = TaxAccountingService.calculate_invoice_breakdown(
        labor_amount=labor_amt,
        parts_amount=parts_amt,
        is_deferred_inspection_only=is_deferred,
        inspection_fee=insp_fee,
        customer_state_code=state_code,
    )

    journal_tx = None
    if record_ledger or booking.status in SETTLED_BOOKING_STATUSES:
        if is_deferred or labor_amt > 0 or parts_amt > 0:
            journal_tx, _ = TaxAccountingService.ensure_booking_journal(booking.id, breakdown)

    device_label = " ".join(
        part for part in [booking.device_brand, booking.device_model, booking.device_category] if part
    ).strip() or 'Appliance Repair'

    payments = [p.to_dict() for p in booking.payments.all()]
    invoice_date = (booking.updated_at or booking.created_at or datetime.now(timezone.utc)).strftime('%d/%m/%Y')

    return api_success(data={
        'invoice_number': f"INV-{booking.id}",
        'invoice_date': invoice_date,
        'booking_id': booking.id,
        'booking_status': booking.status,
        'gstin': TaxAccountingService.PLATFORM_GSTIN,
        'sac_code': breakdown['sac_code'],
        'customer_state_code': state_code,
        'customer_name': booking.customer.name if booking.customer else 'Valued Customer',
        'customer_address': f"{booking.customer_area}, {booking.customer_address} - {booking.customer_pincode}".strip(', '),
        'technician_name': booking.technician.name if booking.technician else 'Assigned Engineer',
        'device': device_label,
        'warranty_eligible': booking.status in WARRANTY_ELIGIBLE_STATUSES and not is_deferred,
        'items': line_items,
        'tax_breakdown': breakdown,
        'payments': payments,
        'ledger_transaction_id': journal_tx.transaction_id if journal_tx else None,
    })


@pricing_bp.route('/gst-invoice/<booking_id>/settle', methods=['POST'])
@roles_required('ADMIN')
def settle_booking_ledger(booking_id):
    """Admin endpoint to post a booking's double-entry GST & TDS settlement journal."""
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return api_error("Booking not found.", status_code=404)

    data = request.get_json(silent=True) or {}
    state_code = str(data.get('state_code') or TaxAccountingService.DEFAULT_STATE_CODE).strip()

    labor_amt, parts_amt, insp_fee, is_deferred, _ = _compute_booking_financial_inputs(booking)
    if not is_deferred and labor_amt <= 0 and parts_amt <= 0:
        return api_error("Booking has no finalized estimate or deferred inspection fee to settle.", status_code=400)

    breakdown = TaxAccountingService.calculate_invoice_breakdown(
        labor_amount=labor_amt,
        parts_amount=parts_amt,
        is_deferred_inspection_only=is_deferred,
        inspection_fee=insp_fee,
        customer_state_code=state_code,
    )
    tx, created = TaxAccountingService.ensure_booking_journal(booking.id, breakdown)

    return api_success(
        data={
            'booking_id': booking.id,
            'transaction_id': tx.transaction_id,
            'created': created,
            'is_balanced': tx.is_balanced,
            'lines_count': len(tx.lines),
            'tax_breakdown': breakdown,
        },
        message="Double-entry GST settlement journal recorded." if created else "Settlement journal already recorded for booking.",
        status_code=201 if created else 200,
    )


@pricing_bp.route('/gstr1-summary', methods=['GET'])
@roles_required('ADMIN')
def get_gstr1_summary():
    """Admin GSTR-1 outward taxable supplies summary schedule."""
    now_utc = datetime.now(timezone.utc)
    try:
        month = int(request.args.get('month', now_utc.month))
        year = int(request.args.get('year', now_utc.year))
    except (TypeError, ValueError):
        return api_error("month and year must be valid integers.", status_code=400)

    if not (1 <= month <= 12) or year < 2000 or year > 2100:
        return api_error("month must be 1-12 and year must be valid.", status_code=400)

    if (request.args.get('sync') or 'true').strip().lower() in ('1', 'true', 'yes'):
        _sync_settled_bookings_to_ledger()

    summary = TaxAccountingService.generate_gstr1_summary(month=month, year=year)
    return api_success(data=summary)


@pricing_bp.route('/ledger-trial-balance', methods=['GET'])
@roles_required('ADMIN')
def get_ledger_trial_balance():
    """Admin general ledger trial balance report."""
    if (request.args.get('sync') or 'true').strip().lower() in ('1', 'true', 'yes'):
        _sync_settled_bookings_to_ledger()

    balance = TaxAccountingService.get_trial_balance()
    return api_success(data=balance)
