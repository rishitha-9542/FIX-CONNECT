"""
Unit tests for Scheduled Exports Engine & Validators:
CSV formula-injection neutralization, HMAC-SHA256 signed tokens & expiry,
SHA-256 integrity checksums, cadence next_run_at math, and filter/recipient validation.
"""

from datetime import datetime, timedelta
import json
import pytest

from backend.domains.scheduled_exports.export_engine import (
    calculate_next_run_at,
    compute_sha256,
    generate_signed_download_token,
    render_export_payload,
    sanitize_csv_cell,
    serialize_csv,
    verify_content_checksum,
    verify_signed_download_token,
)
from backend.domains.scheduled_exports.validators import (
    ExportExpiredError,
    ExportTokenError,
    ExportValidationError,
    validate_code,
    validate_filter_params,
    validate_recipients,
    validate_ttl_minutes,
)


def test_csv_formula_injection_guard_and_serialization():
    assert sanitize_csv_cell('=CMD("calc")') == '\'=CMD("calc")'
    assert sanitize_csv_cell('+SUM(A1:A2)') == "'+SUM(A1:A2)"
    assert sanitize_csv_cell('-2+3') == "'-2+3"
    assert sanitize_csv_cell('@SUM(1,2)') == "'@SUM(1,2)"
    assert sanitize_csv_cell('  =1+1') == "'  =1+1"
    assert sanitize_csv_cell('\t=1+1') == "'\t=1+1"
    assert sanitize_csv_cell('Normal Value') == 'Normal Value'
    assert sanitize_csv_cell(None) == ''

    csv_text = serialize_csv(
        ['booking_id', 'customer_name', 'amount'],
        [
            {'booking_id': 'BK-101', 'customer_name': '=HYPERLINK("http://evil")', 'amount': '199.00'},
            {'booking_id': 'BK-102', 'customer_name': 'Asha, Rao', 'amount': '500.00'},
        ],
    )
    lines = csv_text.strip().split('\n')
    assert lines[0] == 'booking_id,customer_name,amount'
    assert '\'=HYPERLINK' in lines[1]
    assert '"Asha, Rao"' in lines[2]

    empty_csv = serialize_csv(['col_a', 'col_b'], [])
    assert empty_csv.strip() == 'col_a,col_b'


def test_sha256_and_hmac_signed_token_lifecycle():
    secret = 'unit-test-super-secret-key-32chars'
    body = 'col_a,col_b\n1,2\n'
    sha = compute_sha256(body)
    assert len(sha) == 64
    assert verify_content_checksum(body, sha) is True
    assert verify_content_checksum(body + ' ', sha) is False
    assert verify_content_checksum(body, None) is False

    base_now = datetime(2026, 12, 4, 10, 0, 0)
    token, exp_at = generate_signed_download_token(
        job_ref='EXP-20261204-AAAAAA',
        content_sha256=sha,
        secret_key=secret,
        ttl_minutes=30,
        now=base_now,
    )
    assert exp_at == datetime(2026, 12, 4, 10, 30, 0)

    # Valid at +15 minutes
    verified = verify_signed_download_token(
        token=token,
        job_ref='EXP-20261204-AAAAAA',
        content_sha256=sha,
        secret_key=secret,
        now=base_now + timedelta(minutes=15),
    )
    assert verified['valid'] is True

    # Wrong job_ref rejected
    with pytest.raises(ExportTokenError):
        verify_signed_download_token(token, 'EXP-OTHER', sha, secret_key=secret, now=base_now)

    # Wrong content_sha256 rejected
    with pytest.raises(ExportTokenError):
        verify_signed_download_token(token, 'EXP-20261204-AAAAAA', '0' * 64, secret_key=secret, now=base_now)

    # Wrong secret rejected
    with pytest.raises(ExportTokenError):
        verify_signed_download_token(token, 'EXP-20261204-AAAAAA', sha, secret_key='wrong-secret', now=base_now)

    # Tampered expiry timestamp rejected as invalid signature
    exp_str, nonce, sig = token.split('.')
    tampered = f"{int(exp_str) + 9999}.{nonce}.{sig}"
    with pytest.raises(ExportTokenError):
        verify_signed_download_token(tampered, 'EXP-20261204-AAAAAA', sha, secret_key=secret, now=base_now)

    # Missing / malformed tokens rejected
    for bad in (None, '', 'not-a-token', 'abc.def.ghi'):
        with pytest.raises(ExportTokenError):
            verify_signed_download_token(bad, 'EXP-20261204-AAAAAA', sha, secret_key=secret, now=base_now)

    # Expired after TTL
    with pytest.raises(ExportExpiredError):
        verify_signed_download_token(
            token=token,
            job_ref='EXP-20261204-AAAAAA',
            content_sha256=sha,
            secret_key=secret,
            now=base_now + timedelta(minutes=31),
        )


def test_cadence_next_run_at_calculator():
    # DAILY_0800: before 08:00 vs at/after 08:00
    assert calculate_next_run_at('DAILY_0800', datetime(2026, 12, 4, 7, 30, 0)) == datetime(2026, 12, 4, 8, 0, 0)
    assert calculate_next_run_at('DAILY_0800', datetime(2026, 12, 4, 8, 0, 0)) == datetime(2026, 12, 5, 8, 0, 0)
    assert calculate_next_run_at('DAILY_0800', datetime(2026, 12, 4, 14, 15, 0)) == datetime(2026, 12, 5, 8, 0, 0)

    # WEEKLY_MON: 2026-12-04 is Friday -> next Monday is 2026-12-07 08:00
    assert calculate_next_run_at('WEEKLY_MON', datetime(2026, 12, 4, 12, 0, 0)) == datetime(2026, 12, 7, 8, 0, 0)
    # Monday before 08:00 -> same day 08:00; Monday at 08:00 -> +7 days
    assert calculate_next_run_at('WEEKLY_MON', datetime(2026, 12, 7, 7, 59, 0)) == datetime(2026, 12, 7, 8, 0, 0)
    assert calculate_next_run_at('WEEKLY_MON', datetime(2026, 12, 7, 8, 0, 0)) == datetime(2026, 12, 14, 8, 0, 0)

    # MONTHLY_1ST: 1st before 08:00 -> same day; after -> 1st of next month; Dec -> Jan next year
    assert calculate_next_run_at('MONTHLY_1ST', datetime(2026, 12, 1, 6, 0, 0)) == datetime(2026, 12, 1, 8, 0, 0)
    assert calculate_next_run_at('MONTHLY_1ST', datetime(2026, 12, 1, 8, 1, 0)) == datetime(2027, 1, 1, 8, 0, 0)
    assert calculate_next_run_at('MONTHLY_1ST', datetime(2026, 11, 15, 10, 0, 0)) == datetime(2026, 12, 1, 8, 0, 0)

    with pytest.raises(ExportValidationError):
        calculate_next_run_at('HOURLY', datetime(2026, 12, 4, 10, 0, 0))


def test_render_export_payload_formats_and_validators():
    agg = {
        'columns': ['sku', 'stock_gross_value_inr'],
        'rows': [{'sku': 'OEM-CAP-01', 'stock_gross_value_inr': '1180.00'}],
        'summary': {'sku_count': 1, 'total_gross_valuation_inr': '1180.00'},
    }
    ts = datetime(2026, 12, 4, 9, 0, 0)

    json_res = render_export_payload('PARTS_VALUATION', 'JSON', agg, {'oem_only': True}, generated_at=ts)
    parsed = json.loads(json_res['content_body'])
    assert parsed['dataset_key'] == 'PARTS_VALUATION'
    assert parsed['row_count'] == 1
    assert parsed['summary']['total_gross_valuation_inr'] == '1180.00'
    assert json_res['file_size_bytes'] == len(json_res['content_body'].encode('utf-8'))
    assert verify_content_checksum(json_res['content_body'], json_res['content_sha256']) is True

    exec_res = render_export_payload('PARTS_VALUATION', 'EXECUTIVE_SUMMARY', agg, {}, generated_at=ts)
    assert 'FIXCONNECT EXECUTIVE BRIEFING :: PARTS_VALUATION' in exec_res['content_body']
    assert 'Total Gross Valuation Inr: 1180.00' in exec_res['content_body']

    # Validator checks
    assert validate_code('gst_rev_01', 'filter_code') == 'GST_REV_01'
    with pytest.raises(ExportValidationError):
        validate_code('bad code!', 'filter_code')

    assert validate_recipients('CFO@fixconnect.in, ops@fixconnect.in, cfo@fixconnect.in') == [
        'cfo@fixconnect.in',
        'ops@fixconnect.in',
    ]
    with pytest.raises(ExportValidationError):
        validate_recipients('not-an-email')
    with pytest.raises(ExportValidationError):
        validate_recipients([])

    cleaned = validate_filter_params('GST_REVENUE', {'start_date': '2026-12-01', 'end_date': '2026-12-04', 'min_amount': '199'})
    assert cleaned['min_amount'] == '199.00'
    with pytest.raises(ExportValidationError):
        validate_filter_params('GST_REVENUE', {'start_date': '2026-12-05', 'end_date': '2026-12-01'})
    with pytest.raises(ExportValidationError):
        validate_filter_params('GST_REVENUE', {'unknown_key': 1})
    with pytest.raises(ExportValidationError):
        validate_ttl_minutes(0)
