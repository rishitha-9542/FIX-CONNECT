"""
FIXCONNECT - Support Desk Validators & State Machine
Enforces input validation, attachment MIME/size sanitization, RBAC errors, and ticket lifecycle rules.
"""

from datetime import datetime, timedelta, timezone
import os
import re

from backend.domains.support_desk.models import (
    MACRO_LANGUAGES,
    SUPPORT_CATEGORIES,
    SUPPORT_CHANNELS,
    SUPPORT_PRIORITIES,
    SUPPORT_STATUSES,
)

MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_ATTACHMENTS_PER_COMMENT = 5
MAX_REOPEN_COUNT = 3
REOPEN_WINDOW_DAYS = 7

ALLOWED_ATTACHMENT_MIME_TYPES = frozenset({
    'image/png',
    'image/jpeg',
    'image/webp',
    'application/pdf',
    'text/plain',
    'text/csv',
})

ALLOWED_ATTACHMENT_EXTENSIONS = frozenset({
    '.png',
    '.jpg',
    '.jpeg',
    '.webp',
    '.pdf',
    '.txt',
    '.log',
    '.csv',
})

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    'OPEN': {'TRIAGED', 'IN_PROGRESS', 'WAITING_ON_CUSTOMER', 'ESCALATED', 'RESOLVED', 'CLOSED'},
    'TRIAGED': {'IN_PROGRESS', 'WAITING_ON_CUSTOMER', 'ESCALATED', 'RESOLVED', 'CLOSED'},
    'IN_PROGRESS': {'WAITING_ON_CUSTOMER', 'ESCALATED', 'RESOLVED', 'CLOSED'},
    'WAITING_ON_CUSTOMER': {'IN_PROGRESS', 'ESCALATED', 'RESOLVED', 'CLOSED'},
    'ESCALATED': {'IN_PROGRESS', 'WAITING_ON_CUSTOMER', 'RESOLVED', 'CLOSED'},
    'RESOLVED': {'CLOSED', 'REOPENED', 'IN_PROGRESS'},
    'CLOSED': {'REOPENED'},
    'REOPENED': {'TRIAGED', 'IN_PROGRESS', 'WAITING_ON_CUSTOMER', 'ESCALATED', 'RESOLVED', 'CLOSED'},
}

_BOOKING_ID_RE = re.compile(r'^[A-Za-z0-9_-]{2,40}$')
_MACRO_CODE_RE = re.compile(r'^[A-Z0-9_]{2,64}$')
_TAG_RE = re.compile(r'^[a-z0-9_-]{1,32}$')


class SupportDeskError(Exception):
    """Base domain exception carrying HTTP status code and optional structured error details."""

    status_code = 400

    def __init__(self, message: str, errors=None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.errors = errors
        if status_code is not None:
            self.status_code = status_code


class SupportValidationError(SupportDeskError):
    status_code = 400


class SupportPermissionError(SupportDeskError):
    status_code = 403


class SupportNotFoundError(SupportDeskError):
    status_code = 404


class SupportStateError(SupportDeskError):
    status_code = 409


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def validate_enum(value: str | None, allowed: tuple[str, ...], field_name: str, default: str | None = None) -> str:
    """Validates and normalizes an upper-case enum field."""
    if value is None or str(value).strip() == '':
        if default is not None:
            return default
        raise SupportValidationError(f"{field_name} is required.")
    normalized = str(value).strip().upper()
    if normalized not in allowed:
        raise SupportValidationError(
            f"Invalid {field_name} '{value}'. Allowed values: {', '.join(allowed)}."
        )
    return normalized


def validate_channel(channel: str | None) -> str:
    return validate_enum(channel, SUPPORT_CHANNELS, 'channel', default='WEB_PORTAL')


def validate_category(category: str | None) -> str:
    return validate_enum(category, SUPPORT_CATEGORIES, 'category', default='GENERAL')


def validate_priority(priority: str | None) -> str:
    return validate_enum(priority, SUPPORT_PRIORITIES, 'priority', default='MEDIUM')


def validate_subject_description(subject: str | None, description: str | None) -> tuple[str, str]:
    clean_subject = (subject or '').strip()
    clean_desc = (description or '').strip()
    if len(clean_subject) < 3 or len(clean_subject) > 255:
        raise SupportValidationError("Subject must be between 3 and 255 characters.")
    if len(clean_desc) < 5 or len(clean_desc) > 5000:
        raise SupportValidationError("Description must be between 5 and 5000 characters.")
    return clean_subject, clean_desc


def validate_booking_id(booking_id: str | None) -> str | None:
    if booking_id is None or str(booking_id).strip() == '':
        return None
    cleaned = str(booking_id).strip()
    if not _BOOKING_ID_RE.match(cleaned):
        raise SupportValidationError(
            "booking_id must be 2-40 characters using only letters, digits, '-' or '_'."
        )
    return cleaned


def validate_tags(tags) -> list[str]:
    if tags is None:
        return []
    if not isinstance(tags, list):
        raise SupportValidationError("tags must be a list of strings.")
    cleaned: list[str] = []
    for raw in tags[:10]:
        tag = str(raw or '').strip().lower()
        if not tag:
            continue
        if not _TAG_RE.match(tag):
            raise SupportValidationError(f"Invalid tag '{raw}'. Use 1-32 lowercase alphanumeric, '-' or '_' characters.")
        if tag not in cleaned:
            cleaned.append(tag)
    return cleaned


def validate_comment_body(body: str | None) -> str:
    cleaned = (body or '').strip()
    if not cleaned or len(cleaned) > 5000:
        raise SupportValidationError("Comment body must be between 1 and 5000 characters.")
    return cleaned


def sanitize_attachments(attachments) -> list[dict]:
    """
    Validates and sanitizes attachment metadata (no raw binary uploads).
    Enforces safe MIME allowlist, extension allowlist, and size <= 10MB.
    """
    if attachments is None:
        return []
    if not isinstance(attachments, list):
        raise SupportValidationError("attachments must be a list of attachment metadata objects.")
    if len(attachments) > MAX_ATTACHMENTS_PER_COMMENT:
        raise SupportValidationError(f"At most {MAX_ATTACHMENTS_PER_COMMENT} attachments are allowed per comment.")

    sanitized: list[dict] = []
    for idx, item in enumerate(attachments):
        if not isinstance(item, dict):
            raise SupportValidationError(f"Attachment at index {idx} must be an object.")

        raw_name = str(item.get('filename') or '').strip()
        if not raw_name:
            raise SupportValidationError(f"Attachment at index {idx} is missing filename.")
        safe_name = os.path.basename(raw_name.replace('\\', '/'))
        if not safe_name or safe_name.startswith('.') or '..' in raw_name:
            raise SupportValidationError(f"Invalid attachment filename '{raw_name}'.")

        _, ext = os.path.splitext(safe_name)
        if ext.lower() not in ALLOWED_ATTACHMENT_EXTENSIONS:
            raise SupportValidationError(
                f"Attachment extension '{ext or '(none)'}' is not permitted."
            )

        mime_type = str(item.get('mime_type') or '').strip().lower()
        if mime_type not in ALLOWED_ATTACHMENT_MIME_TYPES:
            raise SupportValidationError(
                f"Unsupported or unsafe MIME type '{mime_type}'. Allowed: {', '.join(sorted(ALLOWED_ATTACHMENT_MIME_TYPES))}."
            )

        raw_size = item.get('size_bytes')
        if isinstance(raw_size, bool) or raw_size is None:
            raise SupportValidationError(f"Attachment '{safe_name}' must specify integer size_bytes.")
        try:
            size_bytes = int(raw_size)
        except (TypeError, ValueError) as exc:
            raise SupportValidationError(f"Invalid size_bytes for attachment '{safe_name}'.") from exc

        if size_bytes <= 0 or size_bytes > MAX_ATTACHMENT_BYTES:
            raise SupportValidationError(
                f"Attachment '{safe_name}' size must be between 1 byte and {MAX_ATTACHMENT_BYTES} bytes (10 MB)."
            )

        sanitized.append({
            'filename': safe_name[:120],
            'mime_type': mime_type,
            'size_bytes': size_bytes,
            'checksum_sha256': str(item.get('checksum_sha256') or '')[:64] or None,
        })

    return sanitized


def validate_status_transition(current_status: str, new_status: str) -> str:
    target = validate_enum(new_status, SUPPORT_STATUSES, 'status')
    if target == current_status:
        raise SupportStateError(f"Ticket is already in status '{current_status}'.")
    allowed_targets = ALLOWED_TRANSITIONS.get(current_status, set())
    if target not in allowed_targets:
        raise SupportStateError(
            f"Transition from '{current_status}' to '{target}' is not allowed."
        )
    return target


def validate_reopen(ticket, now: datetime | None = None) -> None:
    """Enforces reopen rules: only RESOLVED/CLOSED, <= 3 reopens, and within 7 days of closure."""
    current_time = now or _utcnow()
    if ticket.status not in ('RESOLVED', 'CLOSED'):
        raise SupportStateError(
            f"Only RESOLVED or CLOSED tickets can be reopened (current status: {ticket.status})."
        )
    if (ticket.reopen_count or 0) >= MAX_REOPEN_COUNT:
        raise SupportStateError(
            f"Ticket has reached the maximum reopen limit of {MAX_REOPEN_COUNT}."
        )
    reference_ts = ticket.resolved_at or ticket.updated_at or ticket.created_at
    if reference_ts and (current_time - reference_ts) > timedelta(days=REOPEN_WINDOW_DAYS):
        raise SupportStateError(
            f"Ticket cannot be reopened after {REOPEN_WINDOW_DAYS} days from resolution/closure."
        )


def validate_csat(ticket, score, feedback: str | None = None) -> tuple[int, str | None]:
    if ticket.status not in ('RESOLVED', 'CLOSED'):
        raise SupportStateError(
            f"CSAT ratings are only allowed for RESOLVED or CLOSED tickets (current status: {ticket.status})."
        )
    if ticket.csat_score is not None:
        raise SupportStateError("CSAT rating has already been submitted for this ticket.")
    if isinstance(score, bool) or score is None:
        raise SupportValidationError("CSAT score must be an integer between 1 and 5.")
    try:
        numeric_score = int(score)
    except (TypeError, ValueError) as exc:
        raise SupportValidationError("CSAT score must be an integer between 1 and 5.") from exc
    if numeric_score < 1 or numeric_score > 5:
        raise SupportValidationError("CSAT score must be between 1 and 5.")

    clean_feedback = (feedback or '').strip()
    if len(clean_feedback) > 2000:
        raise SupportValidationError("CSAT feedback cannot exceed 2000 characters.")
    return numeric_score, clean_feedback or None


def validate_macro_payload(data: dict) -> dict:
    if not isinstance(data, dict):
        raise SupportValidationError("Invalid JSON payload for macro.")
    macro_code = str(data.get('macro_code') or '').strip().upper()
    if not _MACRO_CODE_RE.match(macro_code):
        raise SupportValidationError(
            "macro_code must be 2-64 uppercase alphanumeric or underscore characters."
        )
    title = str(data.get('title') or '').strip()
    if len(title) < 2 or len(title) > 150:
        raise SupportValidationError("Macro title must be between 2 and 150 characters.")
    category = validate_category(data.get('category', 'GENERAL'))
    raw_lang = str(data.get('language') or 'en').strip().lower()
    if raw_lang not in MACRO_LANGUAGES:
        raise SupportValidationError(
            f"Invalid language '{raw_lang}'. Allowed: {', '.join(MACRO_LANGUAGES)}."
        )
    template_body = str(data.get('template_body') or '').strip()
    if not template_body or len(template_body) > 5000:
        raise SupportValidationError("template_body must be between 1 and 5000 characters.")

    return {
        'macro_code': macro_code,
        'title': title,
        'category': category,
        'language': raw_lang,
        'template_body': template_body,
        'is_active': bool(data.get('is_active', True)),
    }
