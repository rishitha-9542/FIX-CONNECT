"""
FIXCONNECT - Communications Template Engine
Handles TRAI 19-digit DLT validation, strict {{var}} placeholder extraction & rendering,
GSM-7/UCS-2 SMS segment enforcement, deterministic weighted A/B selection, and CTR analytics.
"""

from decimal import Decimal, ROUND_HALF_UP
import hashlib
import html
import re
from typing import Any, Dict, List, Optional, Sequence


class CommsTemplateError(Exception):
    """Typed domain error for communications template validation and rendering."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


DLT_ID_PATTERN = re.compile(r'^\d{19}$')
VAR_NAME_PATTERN = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]*$')
ANY_MUSTACHE_PATTERN = re.compile(r'\{\{(.*?)\}\}', re.DOTALL)
VALID_PLACEHOLDER_PATTERN = re.compile(r'\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}')

MAX_SMS_SEGMENTS = 4

# Standard GSM 03.38 7-bit basic character set (plus common newline/space)
GSM7_BASIC_CHARS = set(
    "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?"
    "¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà"
)
GSM7_EXTENDED_CHARS = set("^{}\\[~]|€")


def validate_dlt_template_id(channel: str, dlt_template_id: Optional[str]) -> Optional[str]:
    """
    Validates TRAI DLT 19-digit Template ID.
    Mandatory for SMS templates; optional for other channels (if supplied, must still be 19 digits).
    """
    norm_channel = str(channel or '').strip().upper()
    cleaned = str(dlt_template_id or '').strip()

    if norm_channel == 'SMS':
        if not cleaned or not DLT_ID_PATTERN.match(cleaned):
            raise CommsTemplateError(
                "SMS templates require a valid 19-digit TRAI DLT template ID (e.g., 1107161234567890123)"
            )
        return cleaned

    if not cleaned:
        return None
    if not DLT_ID_PATTERN.match(cleaned):
        raise CommsTemplateError("If provided, dlt_template_id must be exactly 19 numeric digits")
    return cleaned


def extract_placeholders(text: str) -> List[str]:
    """
    Extracts ordered unique {{var_name}} placeholders from template text.
    Rejects malformed braces or invalid identifier expressions.
    """
    raw = str(text or '')

    # Check for malformed inner expressions inside {{ ... }}
    for match in ANY_MUSTACHE_PATTERN.finditer(raw):
        inner = match.group(1).strip()
        if not VAR_NAME_PATTERN.match(inner):
            raise CommsTemplateError(
                f"Invalid placeholder syntax '{{{{{match.group(1)}}}}}'; expected {{var_name}}"
            )

    # Check for unbalanced {{ or }} outside valid tokens
    stripped = VALID_PLACEHOLDER_PATTERN.sub('', raw)
    if '{{' in stripped or '}}' in stripped:
        raise CommsTemplateError("Unbalanced placeholder braces '{{' or '}}' detected in template")

    seen: List[str] = []
    for match in VALID_PLACEHOLDER_PATTERN.finditer(raw):
        name = match.group(1)
        if name not in seen:
            seen.append(name)
    return seen


def compute_sms_segments(text: str) -> Dict[str, Any]:
    """
    Calculates SMS encoding (GSM-7 vs UCS-2) and segment count.
    GSM-7: 160 chars for 1 segment, 153 chars/segment for multi-part (extended chars count as 2 septets).
    UCS-2 (e.g., Hindi/Telugu Unicode): 70 chars for 1 segment, 67 chars/segment for multi-part.
    """
    content = str(text or '')
    if not content:
        return {
            'encoding': 'GSM-7',
            'char_count': 0,
            'unit_count': 0,
            'segment_count': 1,
            'max_allowed_segments': MAX_SMS_SEGMENTS,
        }

    is_gsm7 = True
    septets = 0
    for ch in content:
        if ch in GSM7_BASIC_CHARS:
            septets += 1
        elif ch in GSM7_EXTENDED_CHARS:
            septets += 2
        else:
            is_gsm7 = False
            break

    if is_gsm7:
        segments = 1 if septets <= 160 else (septets + 152) // 153
        return {
            'encoding': 'GSM-7',
            'char_count': len(content),
            'unit_count': septets,
            'segment_count': segments,
            'max_allowed_segments': MAX_SMS_SEGMENTS,
        }

    char_len = len(content)
    segments = 1 if char_len <= 70 else (char_len + 66) // 67
    return {
        'encoding': 'UCS-2',
        'char_count': char_len,
        'unit_count': char_len,
        'segment_count': segments,
        'max_allowed_segments': MAX_SMS_SEGMENTS,
    }


def _sanitize_var_value(value: Any, escape_html: bool) -> str:
    text = str(value).replace('\x00', '').replace('\r', '')
    if escape_html:
        return html.escape(text, quote=True)
    return text


def strict_render_template(
    body_text: str,
    variables: Optional[Dict[str, Any]],
    channel: str,
    subject_line: Optional[str] = None,
    required_vars: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    Renders body_text (and optional subject_line) strictly:
    1. All placeholders + required_vars must be supplied and non-blank.
    2. EMAIL body values are HTML-escaped; SMS/WHATSAPP/PUSH use plaintext substitution.
    3. Rejects any unresolved {{ / }} tokens post-render.
    4. Rejects SMS payloads exceeding MAX_SMS_SEGMENTS (4).
    """
    norm_channel = str(channel or '').strip().upper()
    vars_dict = variables if isinstance(variables, dict) else {}

    body_vars = extract_placeholders(body_text)
    subject_vars = extract_placeholders(subject_line) if subject_line else []
    needed: List[str] = []
    for key in list(body_vars) + list(subject_vars) + list(required_vars or []):
        if key not in needed:
            needed.append(key)

    missing = []
    for key in needed:
        if key not in vars_dict:
            missing.append(key)
            continue
        val = vars_dict[key]
        if val is None:
            missing.append(key)
        elif isinstance(val, str) and not val.strip():
            missing.append(key)

    if missing:
        raise CommsTemplateError(
            f"Missing or empty required variable(s): {', '.join(sorted(missing))}"
        )

    escape_body = norm_channel == 'EMAIL'

    def _replace_body(match: re.Match) -> str:
        key = match.group(1)
        return _sanitize_var_value(vars_dict[key], escape_html=escape_body)

    def _replace_plain(match: re.Match) -> str:
        key = match.group(1)
        return _sanitize_var_value(vars_dict[key], escape_html=False)

    rendered_body = VALID_PLACEHOLDER_PATTERN.sub(_replace_body, str(body_text or ''))
    rendered_subject = (
        VALID_PLACEHOLDER_PATTERN.sub(_replace_plain, str(subject_line))
        if subject_line is not None
        else None
    )

    if '{{' in rendered_body or '}}' in rendered_body:
        raise CommsTemplateError("Unresolved placeholder detected in rendered body")
    if rendered_subject and ('{{' in rendered_subject or '}}' in rendered_subject):
        raise CommsTemplateError("Unresolved placeholder detected in rendered subject")

    sms_metrics = None
    if norm_channel == 'SMS':
        sms_metrics = compute_sms_segments(rendered_body)
        if sms_metrics['segment_count'] > MAX_SMS_SEGMENTS:
            raise CommsTemplateError(
                f"Rendered SMS exceeds maximum {MAX_SMS_SEGMENTS} segments "
                f"(got {sms_metrics['segment_count']} {sms_metrics['encoding']} segments, "
                f"{sms_metrics['char_count']} chars)"
            )

    return {
        'rendered_subject': rendered_subject,
        'rendered_body': rendered_body,
        'placeholders_used': body_vars + [v for v in subject_vars if v not in body_vars],
        'sms_metrics': sms_metrics,
    }


def select_ab_variant(variants: Sequence[Any], dispatch_seed: str) -> Any:
    """
    Deterministically selects an active variant using weighted SHA-256 bucketing.
    """
    active = [v for v in variants if getattr(v, 'is_active', True)]
    if not active:
        raise CommsTemplateError("No active variants available for selection", status_code=404)

    ordered = sorted(
        active,
        key=lambda v: (str(getattr(v, 'variant_label', '')), int(getattr(v, 'id', 0) or 0)),
    )
    if len(ordered) == 1:
        return ordered[0]

    weights = [max(1, int(getattr(v, 'traffic_weight_pct', 1) or 1)) for v in ordered]
    total_weight = sum(weights)
    seed_bytes = str(dispatch_seed or 'default-seed').encode('utf-8')
    digest = hashlib.sha256(seed_bytes).digest()
    bucket = int.from_bytes(digest[:8], 'big') % total_weight

    cumulative = 0
    for variant, weight in zip(ordered, weights):
        cumulative += weight
        if bucket < cumulative:
            return variant
    return ordered[-1]


def mask_recipient(recipient: str, channel: str) -> str:
    """Masks recipient contact details before persisting render/dispatch audit logs."""
    raw = str(recipient or '').strip()
    if not raw:
        return '***'

    norm_channel = str(channel or '').strip().upper()
    if '@' in raw:
        local, _, domain = raw.partition('@')
        prefix = local[:2] if len(local) >= 2 else local[:1]
        return f"{prefix}***@{domain}"[:120]

    digits = re.sub(r'\D', '', raw)
    if norm_channel in ('SMS', 'WHATSAPP') and len(digits) >= 4:
        masked_len = max(4, len(digits) - 4)
        return ('*' * masked_len) + digits[-4:]

    if len(raw) <= 6:
        return raw[:1] + '***'
    return f"{raw[:4]}****{raw[-4:]}"[:120]


def _pct(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    ratio = (Decimal(numerator) * Decimal('100')) / Decimal(denominator)
    return float(ratio.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def compute_variant_analytics(variants: Sequence[Any]) -> Dict[str, Any]:
    """
    Computes exact Decimal-rounded delivery rate and CTR analytics across variants.
    CTR = clicked_count / delivered_count * 100 (or 0.0 if delivered_count == 0).
    """
    rows: List[Dict[str, Any]] = []
    total_sent = 0
    total_delivered = 0
    total_clicked = 0

    for v in variants:
        sent = int(getattr(v, 'sent_count', 0) or 0)
        delivered = int(getattr(v, 'delivered_count', 0) or 0)
        clicked = int(getattr(v, 'clicked_count', 0) or 0)

        total_sent += sent
        total_delivered += delivered
        total_clicked += clicked

        delivery_rate = _pct(delivered, sent)
        ctr = _pct(clicked, delivered)
        click_through_sent = _pct(clicked, sent)

        rows.append({
            'variant_id': getattr(v, 'id', None),
            'variant_ref': getattr(v, 'variant_ref', None),
            'language': getattr(v, 'language', None),
            'variant_label': getattr(v, 'variant_label', None),
            'version_num': getattr(v, 'version_num', None),
            'traffic_weight_pct': getattr(v, 'traffic_weight_pct', None),
            'is_active': bool(getattr(v, 'is_active', True)),
            'sent_count': sent,
            'delivered_count': delivered,
            'clicked_count': clicked,
            'delivery_rate_pct': delivery_rate,
            'ctr_pct': ctr,
            'click_through_sent_pct': click_through_sent,
        })

    winning_variant_ref = None
    eligible = [r for r in rows if r['delivered_count'] > 0]
    if eligible:
        winner = max(
            eligible,
            key=lambda r: (r['ctr_pct'], r['delivery_rate_pct'], r['sent_count']),
        )
        winning_variant_ref = winner['variant_ref']

    return {
        'variants': rows,
        'totals': {
            'sent_count': total_sent,
            'delivered_count': total_delivered,
            'clicked_count': total_clicked,
            'delivery_rate_pct': _pct(total_delivered, total_sent),
            'ctr_pct': _pct(total_clicked, total_delivered),
        },
        'winning_variant_ref': winning_variant_ref,
    }
