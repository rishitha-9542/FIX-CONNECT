"""
FIXCONNECT - HMAC Webhook Signing, Retry Backoff & Tally/Zoho ERP Payload Engine
"""

from datetime import datetime, timedelta
from decimal import Decimal
import hashlib
import hmac
import json
import secrets
from typing import Any, Dict, Tuple
from xml.sax.saxutils import escape as xml_escape


RETRY_SCHEDULE_SECONDS = (30, 120, 600, 1800, 3600)
CIRCUIT_FAILURE_THRESHOLD = 5


def generate_partner_api_key() -> Tuple[str, str, str]:
    """Generates (plaintext_api_key, prefix, sha256_hash)."""
    prefix = f"fc_live_{secrets.token_hex(4)}"
    secret_part = secrets.token_urlsafe(24)
    plaintext = f"{prefix}.{secret_part}"
    digest = hashlib.sha256(plaintext.encode('utf-8')).hexdigest()
    return plaintext, prefix, digest


def verify_partner_api_key(plaintext_key: str, expected_hash: str) -> bool:
    candidate = hashlib.sha256(str(plaintext_key or '').encode('utf-8')).hexdigest()
    return hmac.compare_digest(candidate, expected_hash)


def sign_webhook_payload(secret: str, payload_obj: Dict[str, Any], timestamp: int) -> Tuple[str, str]:
    """Produces canonical JSON body and Stripe-style 't=<ts>,v1=<hex>' signature header."""
    canonical_json = json.dumps(payload_obj, sort_keys=True, separators=(',', ':'))
    signed_content = f"{timestamp}.{canonical_json}".encode('utf-8')
    digest = hmac.new(secret.encode('utf-8'), signed_content, hashlib.sha256).hexdigest()
    return canonical_json, f"t={timestamp},v1={digest}"


def verify_webhook_signature(
    secret: str,
    canonical_json: str,
    signature_header: str,
    *,
    now_ts: int,
    tolerance_seconds: int = 300,
) -> bool:
    """Verifies HMAC-SHA256 webhook signature and guards against replay outside tolerance."""
    parts = dict(item.split('=', 1) for item in str(signature_header or '').split(',') if '=' in item)
    if 't' not in parts or 'v1' not in parts:
        return False
    try:
        ts = int(parts['t'])
    except ValueError:
        return False
    if abs(now_ts - ts) > tolerance_seconds:
        return False
    expected = hmac.new(
        secret.encode('utf-8'),
        f"{ts}.{canonical_json}".encode('utf-8'),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, parts['v1'])


def compute_next_retry(attempt_count: int, max_retries: int, now: datetime) -> Tuple[str, datetime]:
    """Returns ('RETRYING', next_retry_dt) or ('DLQ', None) when attempts exhausted."""
    if attempt_count >= max_retries:
        return 'DLQ', None
    idx = min(max(0, attempt_count - 1), len(RETRY_SCHEDULE_SECONDS) - 1)
    return 'RETRYING', now + timedelta(seconds=RETRY_SCHEDULE_SECONDS[idx])


def format_tally_prime_xml(
    *,
    entity_type: str,
    entity_id: str,
    party_name: str,
    voucher_date: str,
    taxable_amount: Decimal,
    cgst_amount: Decimal,
    sgst_amount: Decimal,
    igst_amount: Decimal,
) -> str:
    """Builds Tally Prime XML voucher import envelope with escaped fields & balanced dr/cr."""
    total = (taxable_amount + cgst_amount + sgst_amount + igst_amount).quantize(Decimal('0.01'))
    voucher_type = 'Credit Note' if 'CREDIT' in entity_type else 'Sales'
    safe_party = xml_escape(party_name)
    safe_ref = xml_escape(entity_id)
    safe_date = xml_escape(voucher_date.replace('-', ''))

    tax_entries = []
    if cgst_amount > Decimal('0.00'):
        tax_entries.append(
            f"      <ALLLEDGERENTRIES.LIST><LEDGERNAME>Output CGST</LEDGERNAME><ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE><AMOUNT>{cgst_amount}</AMOUNT></ALLLEDGERENTRIES.LIST>"
        )
    if sgst_amount > Decimal('0.00'):
        tax_entries.append(
            f"      <ALLLEDGERENTRIES.LIST><LEDGERNAME>Output SGST</LEDGERNAME><ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE><AMOUNT>{sgst_amount}</AMOUNT></ALLLEDGERENTRIES.LIST>"
        )
    if igst_amount > Decimal('0.00'):
        tax_entries.append(
            f"      <ALLLEDGERENTRIES.LIST><LEDGERNAME>Output IGST</LEDGERNAME><ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE><AMOUNT>{igst_amount}</AMOUNT></ALLLEDGERENTRIES.LIST>"
        )
    tax_xml = "\n".join(tax_entries)

    return (
        "<ENVELOPE>\n"
        "  <HEADER><TALLYREQUEST>Import Data</TALLYREQUEST></HEADER>\n"
        "  <BODY><IMPORTDATA><REQUESTDESC><REPORTNAME>Vouchers</REPORTNAME></REQUESTDESC>\n"
        "  <REQUESTDATA><TALLYMESSAGE>\n"
        f"    <VOUCHER VCHTYPE=\"{voucher_type}\" ACTION=\"Create\">\n"
        f"      <DATE>{safe_date}</DATE>\n"
        f"      <VOUCHERNUMBER>{safe_ref}</VOUCHERNUMBER>\n"
        f"      <PARTYLEDGERNAME>{safe_party}</PARTYLEDGERNAME>\n"
        f"      <ALLLEDGERENTRIES.LIST><LEDGERNAME>{safe_party}</LEDGERNAME><ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE><AMOUNT>-{total}</AMOUNT></ALLLEDGERENTRIES.LIST>\n"
        f"      <ALLLEDGERENTRIES.LIST><LEDGERNAME>Service Revenue</LEDGERNAME><ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE><AMOUNT>{taxable_amount}</AMOUNT></ALLLEDGERENTRIES.LIST>\n"
        f"{tax_xml}\n"
        "    </VOUCHER>\n"
        "  </TALLYMESSAGE></REQUESTDATA></IMPORTDATA></BODY>\n"
        "</ENVELOPE>"
    )


def format_zoho_books_json(
    *,
    entity_id: str,
    party_name: str,
    voucher_date: str,
    taxable_amount: Decimal,
    cgst_amount: Decimal,
    sgst_amount: Decimal,
    igst_amount: Decimal,
) -> str:
    """Formats Zoho Books API v3 compliant invoice payload JSON."""
    payload = {
        'customer_name': party_name,
        'invoice_number': entity_id,
        'date': voucher_date,
        'line_items': [
            {
                'name': f'FixConnect Service Voucher {entity_id}',
                'rate': float(taxable_amount),
                'quantity': 1,
                'tax_breakdown': {
                    'cgst': float(cgst_amount),
                    'sgst': float(sgst_amount),
                    'igst': float(igst_amount),
                },
            }
        ],
        'total': float((taxable_amount + cgst_amount + sgst_amount + igst_amount).quantize(Decimal('0.01'))),
    }
    return json.dumps(payload, indent=2)
