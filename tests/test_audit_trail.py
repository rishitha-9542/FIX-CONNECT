"""
FIXCONNECT - Audit Trail & Cryptographic Ledger Tests
Verifies tamper-evident SHA-256 event chaining and security violation detection.
"""

import pytest
from backend.services.audit_service import AuditService, AuditCategory, AuditSeverity


def test_audit_event_logging_and_chain_integrity():
    AuditService.initialize()

    # Log several events
    ev1 = AuditService.log_event(
        action="TEST_LOGIN_SUCCESS",
        category=AuditCategory.AUTHENTICATION,
        resource_type="USER_ACCOUNT",
        user_id=1,
        user_email="vivek@fixconnect.local",
        user_role="CUSTOMER"
    )
    assert ev1.record_hash is not None

    ev2 = AuditService.log_event(
        action="TEST_BOOKING_CREATED",
        category=AuditCategory.BOOKING_LIFECYCLE,
        resource_type="BOOKING",
        user_id=1,
        resource_id="BK-AUDIT-TEST",
        details={"fee": 0.0}
    )
    assert ev2.prev_hash == ev1.record_hash

    # Verify cryptographic integrity
    is_valid, violations = AuditService.verify_ledger_integrity()
    assert is_valid is True
    assert len(violations) == 0


def test_query_events_and_filtering():
    AuditService.initialize()
    res = AuditService.query_events(action="TEST_LOGIN_SUCCESS", limit=5)
    assert res["total_count"] >= 1
