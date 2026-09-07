"""
FixConnect - Warranty Dispute Arbitration Test Suite
Tests dispute opening, evidence photo logging, binding arbitrator rulings,
and financial compensation disbursement.
"""

import pytest
from backend.services.warranty_dispute_arbitration_service import (
    WarrantyDisputeArbitrationService,
    warranty_dispute_service
)


class TestWarrantyDisputeArbitrationService:

    @pytest.fixture
    def service(self):
        return WarrantyDisputeArbitrationService()

    def test_open_dispute_ticket(self, service):
        ticket = service.open_dispute_ticket(
            dispute_id="DISP-9901",
            booking_id=14001,
            customer_id=1,
            technician_id=101,
            category="REPEAT_FAILURE_SAME_PART",
            customer_claim="AC cooling stopped again after 12 days; compressor buzzing",
            evidence_photo_urls=["https://fixconnect.in/evidence/photo1.jpg"]
        )
        assert ticket["dispute_id"] == "DISP-9901"
        assert ticket["status"] == "OPEN_UNDER_REVIEW"
        assert ticket["auto_revisit_eligible"] is True
        assert len(ticket["evidence_photos"]) == 1

    def test_rule_arbitration_customer_favor(self, service):
        service.open_dispute_ticket(
            dispute_id="DISP-9902",
            booking_id=14002,
            customer_id=2,
            technician_id=102,
            category="REPEAT_FAILURE_SAME_PART",
            customer_claim="Capacitor failed again within 30 days"
        )
        res = service.rule_arbitration_decision(
            dispute_id="DISP-9902",
            arbitrator_id="ADMIN_ARB_01",
            verdict="CUSTOMER_FAVOR",
            action_remedy="FREE_REVISIT",
            compensation_amount_inr=0.0,
            supervisor_notes="Ordered immediate ₹0 revisit with senior master technician"
        )
        assert res["success"] is True
        assert res["verdict"] == "CUSTOMER_FAVOR"
        assert res["remedy"] == "FREE_REVISIT"
        assert len(service.arbitration_ledger) == 1

    def test_rule_arbitration_invalid_ticket(self, service):
        res = service.rule_arbitration_decision(
            dispute_id="NON_EXISTENT",
            arbitrator_id="ADMIN",
            verdict="MUTUAL_SETTLEMENT",
            action_remedy="WALLET_CREDIT"
        )
        assert res["success"] is False
        assert "not found" in res["error"]
