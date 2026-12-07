"""
FIXCONNECT - PII Sanitization & Support SLA Escalation Helper
"""

import re

PHONE_PATTERN = re.compile(r'\b(?:\+91[-\s]?)?[6-9]\d{9}\b')
CARD_PATTERN = re.compile(r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b')


def sanitize_chat_text(raw_text: str) -> tuple[str, bool]:
    """Mask raw 10-digit Indian phone numbers and 16-digit card numbers in chat transcripts."""
    cleaned = PHONE_PATTERN.sub('[REDACTED_PHONE]', str(raw_text or ''))
    cleaned2 = CARD_PATTERN.sub('[REDACTED_CARD]', cleaned)
    changed = cleaned2 != str(raw_text or '')
    return cleaned2, changed
