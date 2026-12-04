"""
Unit tests for HMAC Webhook Signing, Replay Guard, SSRF URL Safety, Retry/DLQ & ERP Payload Adapters.
"""

from datetime import datetime
from decimal import Decimal
import json
import pytest

from backend.domains.integrations_hub.hmac_and_erp_engine import (
    compute_next_retry,
    format_tally_prime_xml,
    format_zoho_books_json,
    generate_partner_api_key,
    sign_webhook_payload,
    verify_partner_api_key,
    verify_webhook_signature,
)
from backend.domains.integrations_hub.validators import IntegrationsHubError, validate_safe_webhook_url


def test_api_key_hashing_and_hmac_replay_protection():
    plain, prefix, digest = generate_partner_api_key()
    assert plain.startswith(prefix)
    assert verify_partner_api_key(plain, digest) is True
    assert verify_partner_api_key(plain + "tamper", digest) is False

    canonical, sig = sign_webhook_payload("whsec_secret_123", {"event": "INVOICE_ISSUED", "amt": 500}, timestamp=1700000100)
    assert verify_webhook_signature("whsec_secret_123", canonical, sig, now_ts=1700000150) is True
    # Outside 300s replay tolerance fails
    assert verify_webhook_signature("whsec_secret_123", canonical, sig, now_ts=1700000900) is False


def test_ssrf_url_guard_and_retry_dlq_schedule():
    assert validate_safe_webhook_url("https://hooks.partner-erp.in/v1/events") == "https://hooks.partner-erp.in/v1/events"
    for bad in ("http://hooks.example.com/hook", "https://127.0.0.1/internal", "https://169.254.169.254/latest", "https://localhost:8000/cb"):
        with pytest.raises(IntegrationsHubError):
            validate_safe_webhook_url(bad)

    now = datetime(2026, 12, 4, 10, 0, 0)
    status1, retry_at = compute_next_retry(1, 3, now)
    assert status1 == "RETRYING"
    assert (retry_at - now).total_seconds() == 30
    status_dlq, retry_none = compute_next_retry(3, 3, now)
    assert status_dlq == "DLQ"
    assert retry_none is None


def test_tally_xml_escaping_and_zoho_json_format():
    xml_out = format_tally_prime_xml(
        entity_type="INVOICE",
        entity_id="INV-2026-11",
        party_name="Rao & Sons <HVAC>",
        voucher_date="2026-12-04",
        taxable_amount=Decimal("1000.00"),
        cgst_amount=Decimal("90.00"),
        sgst_amount=Decimal("90.00"),
        igst_amount=Decimal("0.00"),
    )
    assert "Rao &amp; Sons &lt;HVAC&gt;" in xml_out
    assert "<AMOUNT>-1180.00</AMOUNT>" in xml_out
    assert "<LEDGERNAME>Output CGST</LEDGERNAME>" in xml_out

    zoho_out = json.loads(
        format_zoho_books_json(
            entity_id="INV-2026-12",
            party_name="Krishna Infra",
            voucher_date="2026-12-04",
            taxable_amount=Decimal("2000.00"),
            cgst_amount=Decimal("0.00"),
            sgst_amount=Decimal("0.00"),
            igst_amount=Decimal("360.00"),
        )
    )
    assert zoho_out["total"] == 2360.0
    assert zoho_out["line_items"][0]["tax_breakdown"]["igst"] == 360.0
