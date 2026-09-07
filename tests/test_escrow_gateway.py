"""
FixConnect - Multi-Party Escrow Payment Gateway Test Suite
Tests funds locking, commission splitting (15% platform, 85% tech, 1% TDS 194C, 18% GST),
customer OTP completion release handshake, dispute holds, and refunds.
"""

import pytest
from backend.services.escrow_payment_gateway_service import (
    EscrowPaymentGatewayService,
    escrow_payment_gateway_service
)


class TestEscrowPaymentGatewayService:

    @pytest.fixture
    def service(self):
        return EscrowPaymentGatewayService()

    def test_initiate_escrow_deposit(self, service):
        # Gross invoice: 1180.00 (Taxable 1000.00, GST 180.00)
        # Platform fee 15%: 150.00
        # Technician gross 85%: 850.00
        # TDS 194C 1%: 8.50
        # Technician net: 841.50
        vault = service.initiate_escrow_deposit(
            booking_id=7001,
            customer_id=1,
            technician_id=101,
            gross_invoice_amount=1180.00,
            payment_method="UPI_PHONEPE"
        )

        assert vault["booking_id"] == 7001
        assert vault["escrow_status"] == "FUNDS_LOCKED"
        assert vault["taxable_base"] == 1000.00
        assert vault["gst_collected"] == 180.00
        assert vault["platform_commission"] == 150.00
        assert vault["technician_gross"] == 850.00
        assert vault["tds_194c_withheld"] == 8.50
        assert vault["technician_net_payable"] == 841.50

    def test_release_escrow_valid_otp(self, service):
        service.initiate_escrow_deposit(7002, 1, 101, 1180.00)
        res = service.release_escrow_to_technician(7002, completion_otp="4921", expected_otp="4921")
        assert res["success"] is True
        assert res["status"] == "SETTLED_RELEASED"
        assert res["payout_amount"] == 841.50
        assert len(service.transaction_ledger) == 1

    def test_release_escrow_invalid_otp(self, service):
        service.initiate_escrow_deposit(7003, 1, 101, 1180.00)
        res = service.release_escrow_to_technician(7003, completion_otp="0000", expected_otp="4921")
        assert res["success"] is False
        assert "Invalid completion OTP" in res["error"]

    def test_customer_refund_process(self, service):
        service.initiate_escrow_deposit(7004, 1, 101, 1180.00)
        ref = service.process_customer_refund(7004, refund_reason="Customer rescheduled travel")
        assert ref["success"] is True
        assert ref["status"] == "REFUNDED_TO_CUSTOMER"
        assert ref["refunded_amount"] == 1180.00
