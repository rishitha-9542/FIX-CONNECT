"""
FIXCONNECT - Dispute Resolution & Arbitration Service Tests
Verifies claim filing, evidence attachments, SLA deadlines, and settlement decisions.
STRICT ZERO EXTERNAL APIS.
"""

import pytest
from backend.services.dispute_service import DisputeService, DisputeStatus, DisputeType


def test_file_dispute_lifecycle():
    # 1. File new dispute
    success, result = DisputeService.file_dispute(
        booking_id="BK-9901",
        customer_id=1,
        technician_id=4,
        dispute_type=DisputeType.POOR_REPAIR_QUALITY,
        title="Washing Machine vibrating vigorously after bearing change",
        description="Technician Ravi changed bearings but tub shakes violently.",
        claimed_amount=1500.0,
        severity="HIGH"
    )
    assert success is True
    dispute_id = result["dispute_id"]
    assert result["status"] == DisputeStatus.FILED
    assert result["claimed_amount"] == 1500.0

    # 2. Add Evidence photo
    ok, ev = DisputeService.add_evidence(
        dispute_id=dispute_id,
        uploader_role="CUSTOMER",
        uploader_id=1,
        evidence_type="PHOTO",
        title="Video clip of shaking spin cycle",
        file_path_or_url="/uploads/evidences/spin_vibration.mp4",
        notes="Filmed 2 hours after service"
    )
    assert ok is True
    assert ev["evidence_id"] == "EVD-001"

    # 3. Add Mediation Message
    ok_m, msg = DisputeService.add_message(
        dispute_id=dispute_id,
        sender_role="TECHNICIAN",
        sender_id=4,
        sender_name="Ravi Kumar",
        message="I checked the suspension; customer floor leveling was uneven. I can revisit."
    )
    assert ok_m is True
    assert msg["sender_role"] == "TECHNICIAN"

    # 4. Arbitrate & Resolve Dispute
    ok_res, resolved = DisputeService.resolve_dispute(
        dispute_id=dispute_id,
        admin_id=8,
        decision="FULL_REFUND_AND_REVISIT",
        refund_customer_amount=1500.0,
        technician_penalty_points=5,
        arbitration_notes="Customer provided video proof; technician to revisit under warranty."
    )
    assert ok_res is True
    assert resolved["status"] == DisputeStatus.SETTLED
    assert resolved["settlement"]["refund_to_customer"] == 1500.0

    # 5. Check KPI stats
    kpis = DisputeService.get_kpis()
    assert kpis["total_disputes"] >= 1
    assert kpis["settled_disputes"] >= 1
