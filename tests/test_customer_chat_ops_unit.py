"""
Unit tests for Customer Chat Ops PII sanitizer & validators (Domain 45).
"""

import pytest
from backend.domains.customer_chat_ops.chat_sanitizer import sanitize_chat_text
from backend.domains.customer_chat_ops.validators import ChatOpsError, validate_canned_reply


def test_chat_sanitizer_masks_phone_and_card_numbers():
    cleaned, changed = sanitize_chat_text("Call me at +91 9876543210 or check card 4111-2222-3333-4444")
    assert changed is True
    assert '[REDACTED_PHONE]' in cleaned
    assert '[REDACTED_CARD]' in cleaned

    safe, unchanged = sanitize_chat_text("Technician arrived on time")
    assert unchanged is False and safe == "Technician arrived on time"


def test_canned_reply_validator_rejects_empty_body():
    with pytest.raises(ChatOpsError):
        validate_canned_reply({'category': 'SLA', 'title': 'Short', 'body_template': 'ok'})
