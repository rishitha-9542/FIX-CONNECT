"""
FIXCONNECT - Scheduled Exports Engine
Real database dataset aggregators, formula-injection-safe CSV serializer,
JSON & executive summary renderers, SHA-256 checksums, HMAC-SHA256 expiring
download tokens, and cadence next_run_at calculator.
"""

import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import hmac
import io
import json
import secrets

from flask import current_app, has_app_context

from backend.domains.scheduled_exports.models import CADENCES, DATASET_KEYS, OUTPUT_FORMATS
from backend.domains.scheduled_exports.validators import (
    ExportExpiredError,
    ExportTokenError,
    ExportValidationError,
)
from backend.models.booking import Booking
from backend.models.inventory_operations import SparePartRecord
from backend.models.payment import Payment
from backend.models.user import Technician
from backend.models.warranty import WarrantyClaim

TWO = Decimal('0.01')
ZERO = Decimal('0.00')
HUNDRED = Decimal('100.00')
GST_DIVISOR = Decimal('1.18')

FORMULA_TRIGGER_CHARS = ('=', '+', '-', '@')


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO, rounding=ROUND_HALF_UP)


def _resolve_secret(secret_key: str | None = None) -> str:
    if secret_key:
        return str(secret_key)
    if has_app_context():
        cfg_secret = current_app.config.get('SECRET_KEY')
        if cfg_secret:
            return str(cfg_secret)
    raise ExportValidationError("Signing secret key is not configured.")


# ---------------------------------------------------------------------------
# Formula-Injection-Safe CSV & Format Serializers
# ---------------------------------------------------------------------------

def sanitize_csv_cell(value) -> str:
    """
    Neutralizes spreadsheet formula injection (=, +, -, @, leading tab/CR)
    by prefixing an apostrophe when a cell could be evaluated as a formula.
    """
    if value is None:
        return ''
    text = str(value)
    if not text:
        return ''
    stripped = text.lstrip(' \t\r\n')
    if (
        text[0] in FORMULA_TRIGGER_CHARS
        or text[0] in ('\t', '\r')
        or (stripped and stripped[0] in FORMULA_TRIGGER_CHARS)
    ):
        return "'" + text
    return text


def serialize_csv(columns: list[str], rows: list[dict]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow([sanitize_csv_cell(col) for col in columns])
    for row in rows:
        writer.writerow([sanitize_csv_cell(row.get(col, '')) for col in columns])
    return buf.getvalue()


def serialize_json(
    dataset_key: str,
    rows: list[dict],
    summary: dict,
    filter_params: dict,
    generated_at: datetime,
) -> str:
    payload = {
        'dataset_key': dataset_key,
        'generated_at': generated_at.isoformat(),
        'filter_params': filter_params,
        'row_count': len(rows),
        'summary': summary,
        'rows': rows,
    }
    return json.dumps(payload, indent=2, sort_keys=False)


def serialize_executive_summary(
    dataset_key: str,
    columns: list[str],
    rows: list[dict],
    summary: dict,
    filter_params: dict,
    generated_at: datetime,
) -> str:
    lines = [
        f"FIXCONNECT EXECUTIVE BRIEFING :: {dataset_key}",
        "=" * 64,
        f"Generated At (UTC): {generated_at.strftime('%Y-%m-%d %H:%M:%S')}",
        f"Applied Filters   : {json.dumps(filter_params, sort_keys=True) if filter_params else 'None (Full Dataset)'}",
        f"Total Records     : {len(rows)}",
        "",
        "KEY METRICS",
        "-" * 64,
    ]
    for key, val in summary.items():
        label = key.replace('_', ' ').title()
        lines.append(f"- {label}: {val}")

    lines.append("")
    lines.append("SAMPLE RECORDS (TOP 10)")
    lines.append("-" * 64)
    if not rows:
        lines.append("(No matching records found for the selected filter criteria.)")
    else:
        for idx, row in enumerate(rows[:10], start=1):
            preview_pairs = [f"{col}={row.get(col, '')}" for col in columns[:6]]
            lines.append(f"{idx}. " + " | ".join(preview_pairs))
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Integrity SHA-256 & HMAC-SHA256 Signed Download Tokens
# ---------------------------------------------------------------------------

def compute_sha256(content_body: str) -> str:
    return hashlib.sha256((content_body or '').encode('utf-8')).hexdigest()


def verify_content_checksum(content_body: str, expected_sha256: str | None) -> bool:
    if not expected_sha256:
        return False
    actual = compute_sha256(content_body)
    return hmac.compare_digest(actual, str(expected_sha256))


def generate_signed_download_token(
    job_ref: str,
    content_sha256: str,
    secret_key: str | None = None,
    expires_at: datetime | None = None,
    ttl_minutes: int = 60,
    now: datetime | None = None,
) -> tuple[str, datetime]:
    """
    Generates an HMAC-SHA256 signed download token bound to job_ref, content_sha256,
    a random nonce, and an explicit UTC expiry timestamp.
    """
    secret = _resolve_secret(secret_key)
    ref_now = now or _utcnow()
    exp_dt = expires_at or (ref_now + timedelta(minutes=int(ttl_minutes)))
    exp_dt_utc = exp_dt.replace(tzinfo=timezone.utc) if exp_dt.tzinfo is None else exp_dt.astimezone(timezone.utc)
    exp_ts = int(exp_dt_utc.timestamp())
    nonce = secrets.token_hex(8)

    signing_input = f"{job_ref}|{content_sha256}|{exp_ts}|{nonce}".encode('utf-8')
    sig = hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).hexdigest()
    token = f"{exp_ts}.{nonce}.{sig}"
    return token, exp_dt_utc.replace(tzinfo=None)


def verify_signed_download_token(
    token: str | None,
    job_ref: str,
    content_sha256: str | None,
    secret_key: str | None = None,
    now: datetime | None = None,
) -> dict:
    """
    Verifies HMAC-SHA256 signature and expiration timestamp of a download token.
    Raises ExportTokenError on missing/forged tokens and ExportExpiredError on expiry.
    """
    if not token or not isinstance(token, str):
        raise ExportTokenError("Download token is required.")

    parts = token.strip().split('.')
    if len(parts) != 3:
        raise ExportTokenError("Malformed download token.")

    exp_str, nonce, provided_sig = parts
    try:
        exp_ts = int(exp_str)
    except ValueError as exc:
        raise ExportTokenError("Invalid download token timestamp.") from exc

    if not nonce or not provided_sig:
        raise ExportTokenError("Incomplete download token.")

    secret = _resolve_secret(secret_key)
    signing_input = f"{job_ref}|{content_sha256 or ''}|{exp_ts}|{nonce}".encode('utf-8')
    expected_sig = hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).hexdigest()

    if not hmac.compare_digest(provided_sig, expected_sig):
        raise ExportTokenError("Invalid download token signature.")

    ref_now = now or _utcnow()
    ref_utc = ref_now.replace(tzinfo=timezone.utc) if ref_now.tzinfo is None else ref_now.astimezone(timezone.utc)
    if int(ref_utc.timestamp()) > exp_ts:
        raise ExportExpiredError("Download token has expired.")

    return {
        'valid': True,
        'expires_at': datetime.fromtimestamp(exp_ts, tz=timezone.utc).replace(tzinfo=None),
    }


# ---------------------------------------------------------------------------
# Cadence Schedule Calculator
# ---------------------------------------------------------------------------

def calculate_next_run_at(cadence: str, reference_dt: datetime | None = None) -> datetime:
    """
    Computes the next UTC execution timestamp for DAILY_0800, WEEKLY_MON, or MONTHLY_1ST.
    """
    norm_cadence = str(cadence or '').strip().upper()
    if norm_cadence not in CADENCES:
        raise ExportValidationError(f"Unsupported cadence '{cadence}'.")

    ref = reference_dt or _utcnow()
    if ref.tzinfo is not None:
        ref = ref.astimezone(timezone.utc).replace(tzinfo=None)

    if norm_cadence == 'DAILY_0800':
        candidate = ref.replace(hour=8, minute=0, second=0, microsecond=0)
        if candidate <= ref:
            candidate += timedelta(days=1)
        return candidate

    if norm_cadence == 'WEEKLY_MON':
        days_ahead = (0 - ref.weekday()) % 7
        candidate = (ref + timedelta(days=days_ahead)).replace(hour=8, minute=0, second=0, microsecond=0)
        if candidate <= ref:
            candidate += timedelta(days=7)
        return candidate

    # MONTHLY_1ST
    candidate = ref.replace(day=1, hour=8, minute=0, second=0, microsecond=0)
    if candidate <= ref:
        if ref.month == 12:
            candidate = candidate.replace(year=ref.year + 1, month=1)
        else:
            candidate = candidate.replace(month=ref.month + 1)
    return candidate


# ---------------------------------------------------------------------------
# Real Database Dataset Aggregators
# ---------------------------------------------------------------------------

def _aggregate_bookings_ledger(filter_params: dict) -> dict:
    query = Booking.query
    if filter_params.get('status'):
        query = query.filter(Booking.status == str(filter_params['status']).upper())
    if filter_params.get('area'):
        query = query.filter(Booking.customer_area.ilike(f"%{filter_params['area']}%"))
    if filter_params.get('device_category'):
        query = query.filter(Booking.device_category.ilike(f"%{filter_params['device_category']}%"))
    if filter_params.get('start_date'):
        query = query.filter(Booking.booking_date >= date.fromisoformat(filter_params['start_date']))
    if filter_params.get('end_date'):
        query = query.filter(Booking.booking_date <= date.fromisoformat(filter_params['end_date']))

    limit = int(filter_params.get('limit', 500))
    records = query.order_by(Booking.booking_date.desc(), Booking.id.asc()).limit(limit).all()

    columns = [
        'booking_id',
        'booking_date',
        'time_slot',
        'status',
        'device_category',
        'device_brand',
        'customer_name',
        'customer_area',
        'technician_name',
        'booking_fee',
        'inspection_fee',
    ]

    rows: list[dict] = []
    completed_count = 0
    cancelled_count = 0
    total_booking_fees = ZERO
    total_inspection_est = ZERO

    for b in records:
        if b.status == 'COMPLETED':
            completed_count += 1
        elif b.status == 'CANCELLED':
            cancelled_count += 1

        b_fee = _q(Decimal(str(b.booking_fee or 0)))
        insp_fee = _q(Decimal(str(b.inspection_fee or 199)))
        total_booking_fees += b_fee
        total_inspection_est += insp_fee

        rows.append({
            'booking_id': b.id,
            'booking_date': b.booking_date.isoformat() if b.booking_date else '',
            'time_slot': b.time_slot,
            'status': b.status,
            'device_category': b.device_category,
            'device_brand': b.device_brand or '',
            'customer_name': b.customer.name if b.customer else f"CUST-{b.customer_id}",
            'customer_area': b.customer_area,
            'technician_name': b.technician.name if b.technician else f"TECH-{b.technician_id}",
            'booking_fee': f"{b_fee:.2f}",
            'inspection_fee': f"{insp_fee:.2f}",
        })

    total = len(rows)
    completion_rate = float(_q((Decimal(completed_count) / Decimal(total) * HUNDRED) if total else ZERO))
    summary = {
        'total_bookings': total,
        'completed_bookings': completed_count,
        'cancelled_bookings': cancelled_count,
        'completion_rate_pct': completion_rate,
        'total_booking_fees_inr': f"{_q(total_booking_fees):.2f}",
        'estimated_inspection_value_inr': f"{_q(total_inspection_est):.2f}",
    }
    return {'columns': columns, 'rows': rows, 'summary': summary}


def _aggregate_gst_revenue(filter_params: dict) -> dict:
    query = Payment.query
    if filter_params.get('payment_status'):
        query = query.filter(Payment.payment_status == str(filter_params['payment_status']).upper())
    elif filter_params.get('status'):
        query = query.filter(Payment.payment_status == str(filter_params['status']).upper())
    if filter_params.get('payment_method'):
        query = query.filter(Payment.payment_method == str(filter_params['payment_method']).upper())
    if filter_params.get('payment_type'):
        query = query.filter(Payment.payment_type == str(filter_params['payment_type']).upper())
    if filter_params.get('min_amount'):
        query = query.filter(Payment.amount >= Decimal(str(filter_params['min_amount'])))
    if filter_params.get('start_date'):
        start_dt = datetime.combine(date.fromisoformat(filter_params['start_date']), datetime.min.time())
        query = query.filter(Payment.paid_at >= start_dt)
    if filter_params.get('end_date'):
        end_dt = datetime.combine(date.fromisoformat(filter_params['end_date']), datetime.max.time())
        query = query.filter(Payment.paid_at <= end_dt)

    limit = int(filter_params.get('limit', 500))
    payments = query.order_by(Payment.paid_at.desc(), Payment.id.desc()).limit(limit).all()

    columns = [
        'transaction_id',
        'booking_id',
        'paid_at',
        'payment_type',
        'payment_method',
        'payment_status',
        'gross_amount_inr',
        'taxable_value_inr',
        'cgst_inr',
        'sgst_inr',
        'total_gst_inr',
    ]

    rows: list[dict] = []
    completed_count = 0
    refunded_count = 0
    gross_total = ZERO
    taxable_total = ZERO
    cgst_total = ZERO
    sgst_total = ZERO

    for p in payments:
        gross = _q(Decimal(str(p.amount or 0)))
        taxable = _q(gross / GST_DIVISOR)
        gst_amt = _q(gross - taxable)
        cgst = _q(gst_amt / Decimal('2'))
        sgst = _q(gst_amt - cgst)

        if p.payment_status == 'COMPLETED':
            completed_count += 1
            gross_total += gross
            taxable_total += taxable
            cgst_total += cgst
            sgst_total += sgst
        elif p.payment_status == 'REFUNDED':
            refunded_count += 1

        rows.append({
            'transaction_id': p.transaction_id,
            'booking_id': p.booking_id,
            'paid_at': p.paid_at.isoformat() if p.paid_at else '',
            'payment_type': p.payment_type,
            'payment_method': p.payment_method,
            'payment_status': p.payment_status,
            'gross_amount_inr': f"{gross:.2f}",
            'taxable_value_inr': f"{taxable:.2f}",
            'cgst_inr': f"{cgst:.2f}",
            'sgst_inr': f"{sgst:.2f}",
            'total_gst_inr': f"{gst_amt:.2f}",
        })

    summary = {
        'transaction_count': len(rows),
        'completed_count': completed_count,
        'refunded_count': refunded_count,
        'gross_revenue_inr': f"{_q(gross_total):.2f}",
        'total_taxable_inr': f"{_q(taxable_total):.2f}",
        'total_cgst_inr': f"{_q(cgst_total):.2f}",
        'total_sgst_inr': f"{_q(sgst_total):.2f}",
        'total_gst_inr': f"{_q(cgst_total + sgst_total):.2f}",
    }
    return {'columns': columns, 'rows': rows, 'summary': summary}


def _aggregate_tech_productivity(filter_params: dict) -> dict:
    query = Technician.query
    if filter_params.get('status'):
        query = query.filter(Technician.status == str(filter_params['status']).upper())
    if filter_params.get('availability'):
        query = query.filter(Technician.availability == str(filter_params['availability']).upper())
    if filter_params.get('city'):
        query = query.filter(Technician.city.ilike(f"%{filter_params['city']}%"))
    if filter_params.get('base_area') or filter_params.get('area'):
        area_val = filter_params.get('base_area') or filter_params.get('area')
        query = query.filter(Technician.base_area.ilike(f"%{area_val}%"))
    if filter_params.get('min_reliability') is not None:
        query = query.filter(Technician.reliability_score >= int(filter_params['min_reliability']))

    limit = int(filter_params.get('limit', 500))
    techs = query.order_by(Technician.completed_jobs.desc(), Technician.id.asc()).limit(limit).all()

    columns = [
        'technician_id',
        'name',
        'specialty',
        'base_area',
        'city',
        'status',
        'availability',
        'completed_jobs',
        'rating',
        'on_time_rate_pct',
        'response_rate_pct',
        'no_shows',
        'reliability_score',
    ]

    rows: list[dict] = []
    total_jobs = 0
    rating_sum = ZERO
    rel_sum = Decimal('0')
    ontime_sum = ZERO
    at_risk = 0

    for t in techs:
        rating_dec = _q(Decimal(str(t.rating or 0)))
        ontime_dec = _q(Decimal(str(t.on_time_rate or 0)))
        resp_dec = _q(Decimal(str(t.response_rate or 0)))
        jobs = int(t.completed_jobs or 0)
        rel = int(t.reliability_score or 0)

        total_jobs += jobs
        rating_sum += rating_dec
        ontime_sum += ontime_dec
        rel_sum += Decimal(rel)
        if rel < 80:
            at_risk += 1

        rows.append({
            'technician_id': t.id,
            'name': t.name,
            'specialty': t.specialty,
            'base_area': t.base_area,
            'city': t.city,
            'status': t.status,
            'availability': t.availability,
            'completed_jobs': jobs,
            'rating': f"{rating_dec:.2f}",
            'on_time_rate_pct': f"{ontime_dec:.2f}",
            'response_rate_pct': f"{resp_dec:.2f}",
            'no_shows': int(t.no_shows or 0),
            'reliability_score': rel,
        })

    count = len(rows)
    summary = {
        'technician_count': count,
        'total_completed_jobs': total_jobs,
        'avg_rating': float(_q(rating_sum / Decimal(count))) if count else 0.0,
        'avg_reliability_score': float(_q(rel_sum / Decimal(count))) if count else 0.0,
        'avg_on_time_rate_pct': float(_q(ontime_sum / Decimal(count))) if count else 0.0,
        'at_risk_technicians': at_risk,
    }
    return {'columns': columns, 'rows': rows, 'summary': summary}


def _aggregate_parts_valuation(filter_params: dict) -> dict:
    query = SparePartRecord.query
    if filter_params.get('category'):
        query = query.filter(SparePartRecord.category.ilike(f"%{filter_params['category']}%"))
    if filter_params.get('oem_only') is True:
        query = query.filter(SparePartRecord.is_oem_certified.is_(True))
    if filter_params.get('low_stock_only') is True:
        query = query.filter(SparePartRecord.stock_quantity <= SparePartRecord.reorder_threshold)

    limit = int(filter_params.get('limit', 500))
    parts = query.order_by(SparePartRecord.category.asc(), SparePartRecord.part_id.asc()).limit(limit).all()

    columns = [
        'part_id',
        'sku',
        'name',
        'category',
        'is_oem_certified',
        'stock_quantity',
        'reorder_threshold',
        'low_stock',
        'unit_base_price_inr',
        'gst_percent',
        'stock_base_value_inr',
        'stock_gst_value_inr',
        'stock_gross_value_inr',
    ]

    rows: list[dict] = []
    total_units = 0
    low_stock_count = 0
    base_val_sum = ZERO
    gst_val_sum = ZERO
    gross_val_sum = ZERO

    for p in parts:
        stock = int(p.stock_quantity or 0)
        reorder = int(p.reorder_threshold or 0)
        is_low = stock <= reorder
        unit_base = _q(Decimal(str(p.base_price or 0)))
        gst_pct = _q(Decimal(str(p.gst_percent or 18)))

        stock_base = _q(unit_base * Decimal(stock))
        stock_gst = _q(stock_base * gst_pct / HUNDRED)
        stock_gross = _q(stock_base + stock_gst)

        total_units += stock
        if is_low:
            low_stock_count += 1
        base_val_sum += stock_base
        gst_val_sum += stock_gst
        gross_val_sum += stock_gross

        rows.append({
            'part_id': p.part_id,
            'sku': p.sku,
            'name': p.name,
            'category': p.category,
            'is_oem_certified': bool(p.is_oem_certified),
            'stock_quantity': stock,
            'reorder_threshold': reorder,
            'low_stock': is_low,
            'unit_base_price_inr': f"{unit_base:.2f}",
            'gst_percent': f"{gst_pct:.2f}",
            'stock_base_value_inr': f"{stock_base:.2f}",
            'stock_gst_value_inr': f"{stock_gst:.2f}",
            'stock_gross_value_inr': f"{stock_gross:.2f}",
        })

    summary = {
        'sku_count': len(rows),
        'total_units_in_stock': total_units,
        'low_stock_sku_count': low_stock_count,
        'total_base_valuation_inr': f"{_q(base_val_sum):.2f}",
        'total_gst_valuation_inr': f"{_q(gst_val_sum):.2f}",
        'total_gross_valuation_inr': f"{_q(gross_val_sum):.2f}",
    }
    return {'columns': columns, 'rows': rows, 'summary': summary}


def _aggregate_warranty_claims(filter_params: dict) -> dict:
    query = WarrantyClaim.query
    if filter_params.get('status'):
        query = query.filter(WarrantyClaim.status == str(filter_params['status']).upper())
    if filter_params.get('covered_only') is True:
        query = query.filter(WarrantyClaim.is_covered.is_(True))
    if filter_params.get('start_date'):
        start_dt = datetime.combine(date.fromisoformat(filter_params['start_date']), datetime.min.time())
        query = query.filter(WarrantyClaim.created_at >= start_dt)
    if filter_params.get('end_date'):
        end_dt = datetime.combine(date.fromisoformat(filter_params['end_date']), datetime.max.time())
        query = query.filter(WarrantyClaim.created_at <= end_dt)

    limit = int(filter_params.get('limit', 500))
    claims = query.order_by(WarrantyClaim.created_at.desc(), WarrantyClaim.id.asc()).limit(limit).all()

    columns = [
        'claim_id',
        'original_booking_id',
        'customer_id',
        'technician_id',
        'symptom',
        'claim_date',
        'days_since_repair',
        'is_covered',
        'status',
        'revisit_booking_id',
        'inspection_fee_charged',
        'labor_fee_charged',
    ]

    rows: list[dict] = []
    covered_count = 0
    uncovered_count = 0
    fees_sum = ZERO
    days_sum = 0

    for c in claims:
        covered = bool(c.is_covered)
        if covered:
            covered_count += 1
        else:
            uncovered_count += 1
        insp = _q(Decimal(str(c.inspection_fee_charged or 0)))
        labor = _q(Decimal(str(c.labor_fee_charged or 0)))
        fees_sum += insp + labor
        days_sum += int(c.days_since_repair or 0)

        rows.append({
            'claim_id': c.id,
            'original_booking_id': c.original_booking_id,
            'customer_id': c.customer_id,
            'technician_id': c.technician_id,
            'symptom': c.symptom,
            'claim_date': c.claim_date,
            'days_since_repair': int(c.days_since_repair or 0),
            'is_covered': covered,
            'status': c.status,
            'revisit_booking_id': c.revisit_booking_id or '',
            'inspection_fee_charged': f"{insp:.2f}",
            'labor_fee_charged': f"{labor:.2f}",
        })

    total = len(rows)
    summary = {
        'total_claims': total,
        'covered_claims': covered_count,
        'uncovered_claims': uncovered_count,
        'coverage_rate_pct': float(_q((Decimal(covered_count) / Decimal(total) * HUNDRED) if total else ZERO)),
        'total_fees_charged_inr': f"{_q(fees_sum):.2f}",
        'avg_days_since_repair': round(days_sum / total, 2) if total else 0.0,
    }
    return {'columns': columns, 'rows': rows, 'summary': summary}


DATASET_AGGREGATORS = {
    'BOOKINGS_LEDGER': _aggregate_bookings_ledger,
    'GST_REVENUE': _aggregate_gst_revenue,
    'TECH_PRODUCTIVITY': _aggregate_tech_productivity,
    'PARTS_VALUATION': _aggregate_parts_valuation,
    'WARRANTY_CLAIMS': _aggregate_warranty_claims,
}


def aggregate_dataset(dataset_key: str, filter_params: dict | None = None) -> dict:
    norm_key = str(dataset_key or '').strip().upper()
    aggregator = DATASET_AGGREGATORS.get(norm_key)
    if not aggregator:
        raise ExportValidationError(f"Unsupported dataset_key '{dataset_key}'. Allowed: {', '.join(DATASET_KEYS)}.")
    return aggregator(filter_params or {})


def render_export_payload(
    dataset_key: str,
    output_format: str,
    aggregated: dict,
    filter_params: dict | None = None,
    generated_at: datetime | None = None,
) -> dict:
    """
    Serializes aggregated dataset into CSV (formula-safe), JSON, or EXECUTIVE_SUMMARY,
    and computes byte size + SHA-256 checksum.
    """
    norm_fmt = str(output_format or '').strip().upper()
    if norm_fmt not in OUTPUT_FORMATS:
        raise ExportValidationError(f"Unsupported output_format '{output_format}'.")

    ts = generated_at or _utcnow()
    columns = aggregated['columns']
    rows = aggregated['rows']
    summary = aggregated['summary']
    f_params = filter_params or {}

    if norm_fmt == 'CSV':
        body = serialize_csv(columns, rows)
    elif norm_fmt == 'JSON':
        body = serialize_json(dataset_key, rows, summary, f_params, ts)
    else:
        body = serialize_executive_summary(dataset_key, columns, rows, summary, f_params, ts)

    size_bytes = len(body.encode('utf-8'))
    sha256 = compute_sha256(body)
    return {
        'content_body': body,
        'row_count': len(rows),
        'file_size_bytes': size_bytes,
        'content_sha256': sha256,
    }
