"""
Unit tests for Support Desk triage rules, SLA clock calculations, attachment sanitization,
and status/reopen/CSAT state machine validators.
"""

from datetime import datetime, timedelta
import types

import pytest

from backend.domains.support_desk.sla_timer import (
    add_business_seconds,
    add_sla_seconds,
    calculate_sla_deadlines,
    elapsed_sla_seconds,
    is_ticket_sla_breached,
    pause_resolution_clock,
    resume_resolution_clock,
)
from backend.domains.support_desk.triage_engine import classify_ticket
from backend.domains.support_desk.validators import (
    SupportStateError,
    SupportValidationError,
    sanitize_attachments,
    validate_csat,
    validate_reopen,
    validate_status_transition,
)


def test_triage_safety_keywords_override_to_urgent_safety_desk():
    result = classify_ticket(
        subject="AC indoor unit emitting burning smell and spark",
        description="Smoke started coming from power socket urgently",
        requested_category="GENERAL",
        requested_priority="LOW",
    )
    assert result.category == "SAFETY"
    assert result.queue_name == "SAFETY_DESK"
    assert result.priority == "URGENT"
    assert "safety-critical" in result.tags
    assert result.severity_score >= 100


def test_triage_billing_keyword_routes_to_billing_finance():
    result = classify_ticket(
        subject="Need GST invoice correction and double charged refund",
        description="Payment went through twice for booking",
        requested_category="GENERAL",
        requested_priority="LOW",
    )
    assert result.category == "BILLING"
    assert result.queue_name == "BILLING_FINANCE"
    assert result.priority in ("MEDIUM", "HIGH", "URGENT")


def test_business_hours_sla_skips_overnight_and_sunday():
    # Saturday 2026-12-05 at 19:00 -> only 1h left in Saturday (until 20:00),
    # skips Sunday completely, resumes Monday 2026-12-07 09:00 for remaining 3h -> 12:00.
    sat_evening = datetime(2026, 12, 5, 19, 0, 0)
    due = add_business_seconds(sat_evening, 4 * 3600)
    assert due == datetime(2026, 12, 7, 12, 0, 0)

    # URGENT is 24x7
    urgent_first, urgent_res = calculate_sla_deadlines(sat_evening, "URGENT")
    assert urgent_first == sat_evening + timedelta(minutes=15)
    assert urgent_res == sat_evening + timedelta(hours=4)


def test_sla_pause_and_resume_pushes_resolution_deadline_and_ignores_waiting_status():
    start = datetime(2026, 12, 7, 10, 0, 0)  # Monday 10:00
    ticket = types.SimpleNamespace(
        priority="URGENT",
        status="IN_PROGRESS",
        sla_breached=False,
        first_response_due_at=start + timedelta(minutes=15),
        first_responded_at=start + timedelta(minutes=5),
        resolution_due_at=start + timedelta(hours=4),  # 14:00
        resolved_at=None,
        sla_paused_at=None,
        sla_paused_seconds=0,
    )

    pause_at = start + timedelta(hours=1)
    pause_resolution_clock(ticket, now=pause_at)
    ticket.status = "WAITING_ON_CUSTOMER"

    # Even past original 14:00 due time, waiting status prevents resolution SLA breach
    assert is_ticket_sla_breached(ticket, now=start + timedelta(hours=6)) is False

    resumed_secs = resume_resolution_clock(ticket, now=start + timedelta(hours=3))
    assert resumed_secs == 2 * 3600
    assert ticket.sla_paused_seconds == 2 * 3600
    assert ticket.resolution_due_at == start + timedelta(hours=6)
    assert elapsed_sla_seconds(start, pause_at, "URGENT") == 3600
    assert add_sla_seconds(start, 60, "URGENT") == start + timedelta(minutes=1)


def test_attachment_sanitization_rejects_unsafe_mime_extension_and_traversal():
    ok = sanitize_attachments([
        {"filename": "receipt.pdf", "mime_type": "application/pdf", "size_bytes": 2048}
    ])
    assert len(ok) == 1
    assert ok[0]["filename"] == "receipt.pdf"

    with pytest.raises(SupportValidationError):
        sanitize_attachments([{"filename": "../evil.exe", "mime_type": "application/octet-stream", "size_bytes": 100}])

    with pytest.raises(SupportValidationError):
        sanitize_attachments([{"filename": "script.html", "mime_type": "text/html", "size_bytes": 100}])

    with pytest.raises(SupportValidationError):
        sanitize_attachments([{"filename": "huge.png", "mime_type": "image/png", "size_bytes": 20 * 1024 * 1024}])


def test_status_reopen_and_csat_validations():
    assert validate_status_transition("OPEN", "in_progress") == "IN_PROGRESS"
    with pytest.raises(SupportStateError):
        validate_status_transition("CLOSED", "RESOLVED")

    old_ticket = types.SimpleNamespace(
        status="RESOLVED",
        reopen_count=3,
        resolved_at=datetime.utcnow() - timedelta(days=1),
        updated_at=datetime.utcnow(),
        created_at=datetime.utcnow(),
    )
    with pytest.raises(SupportStateError):
        validate_reopen(old_ticket)

    open_ticket = types.SimpleNamespace(status="OPEN", csat_score=None)
    with pytest.raises(SupportStateError):
        validate_csat(open_ticket, 5)

    resolved_ticket = types.SimpleNamespace(status="RESOLVED", csat_score=None)
    with pytest.raises(SupportValidationError):
        validate_csat(resolved_ticket, 6)
    assert validate_csat(resolved_ticket, 5, "Quick help!") == (5, "Quick help!")
