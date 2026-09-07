"""
FixConnect - Multi-Party Escrow Payment Gateway & Dispute Hold Service
Manages secure payment custody during appliance repair lifecycle:
- Locks customer payment in escrow vault upon job commencement
- Computes platform commission (15%), technician share (85%), statutory TDS 194C (1%), and GST (18%)
- Releases funds to technician wallet upon customer 4-digit OTP completion handshake
- Processes instant refunds upon authorized customer cancellation.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple


class EscrowPaymentGatewayService:
    """
    Financial escrow controller ensuring technician payout guarantee
    and customer quality protection across Andhra Pradesh field services.
    """

    PLATFORM_COMMISSION_PCT = 0.15   # 15% FixConnect Platform fee
    TECHNICIAN_SHARE_PCT = 0.85      # 85% Technician earnings
    TDS_194C_RATE = 0.01             # 1% Income Tax TDS on technician gross
    GST_RATE = 0.18                  # 18% GST (9% CGST + 9% SGST)

    def __init__(self):
        self.escrow_vaults: Dict[int, Dict[str, Any]] = {}
        self.transaction_ledger: List[Dict[str, Any]] = []

    def initiate_escrow_deposit(
        self,
        booking_id: int,
        customer_id: int,
        technician_id: int,
        gross_invoice_amount: float,
        payment_method: str = "UPI_PHONEPE"
    ) -> Dict[str, Any]:
        """
        Deposits and locks customer payment into escrow vault.
        Splits gross invoice into platform fee, technician payout, GST, and TDS.
        """
        # Calculate tax and fee apportionment
        # Assuming gross_invoice_amount is inclusive of 18% GST:
        # Base Taxable = Gross / 1.18
        taxable_base = round(gross_invoice_amount / (1.0 + self.GST_RATE), 2)
        gst_collected = round(gross_invoice_amount - taxable_base, 2)

        # Platform revenue = 15% of taxable base
        platform_fee = round(taxable_base * self.PLATFORM_COMMISSION_PCT, 2)
        # Technician gross = 85% of taxable base
        technician_gross = round(taxable_base * self.TECHNICIAN_SHARE_PCT, 2)
        # Statutory TDS Section 194C (1% deducted from technician gross)
        tds_withheld = round(technician_gross * self.TDS_194C_RATE, 2)
        technician_net_payout = round(technician_gross - tds_withheld, 2)

        escrow_record = {
            "booking_id": booking_id,
            "customer_id": customer_id,
            "technician_id": technician_id,
            "gross_amount": gross_invoice_amount,
            "taxable_base": taxable_base,
            "gst_collected": gst_collected,
            "platform_commission": platform_fee,
            "technician_gross": technician_gross,
            "tds_194c_withheld": tds_withheld,
            "technician_net_payable": technician_net_payout,
            "payment_method": payment_method,
            "escrow_status": "FUNDS_LOCKED",
            "deposit_timestamp": datetime.now().isoformat(),
            "released_timestamp": None,
            "dispute_hold": False
        }

        self.escrow_vaults[booking_id] = escrow_record
        return escrow_record

    def release_escrow_to_technician(
        self,
        booking_id: int,
        completion_otp: str,
        expected_otp: str = "4921"
    ) -> Dict[str, Any]:
        """
        Releases locked funds from escrow into technician bank/UPI wallet
        upon successful customer OTP verification handshake.
        """
        vault = self.escrow_vaults.get(booking_id)
        if not vault:
            return {"success": False, "error": f"Escrow vault for booking {booking_id} not found"}
        if vault["escrow_status"] != "FUNDS_LOCKED":
            return {"success": False, "error": f"Escrow is in state '{vault['escrow_status']}', cannot release"}
        if vault["dispute_hold"]:
            return {"success": False, "error": "Escrow is under dispute hold. Requires admin arbitration."}

        # Verify OTP
        if completion_otp.strip() != expected_otp:
            return {"success": False, "error": "Invalid completion OTP. Customer handshake failed."}

        vault["escrow_status"] = "SETTLED_RELEASED"
        vault["released_timestamp"] = datetime.now().isoformat()

        ledger_entry = {
            "transaction_id": f"TXN-ESC-{booking_id}",
            "booking_id": booking_id,
            "technician_id": vault["technician_id"],
            "disbursed_amount_inr": vault["technician_net_payable"],
            "tds_remitted_inr": vault["tds_194c_withheld"],
            "platform_fee_inr": vault["platform_commission"],
            "settled_at": vault["released_timestamp"]
        }
        self.transaction_ledger.append(ledger_entry)

        return {
            "success": True,
            "booking_id": booking_id,
            "payout_amount": vault["technician_net_payable"],
            "technician_id": vault["technician_id"],
            "status": "SETTLED_RELEASED",
            "message": "Payment released to technician wallet successfully."
        }

    def process_customer_refund(self, booking_id: int, refund_reason: str) -> Dict[str, Any]:
        """Processes instant 100% refund to customer source account."""
        vault = self.escrow_vaults.get(booking_id)
        if not vault:
            return {"success": False, "error": f"Escrow vault for booking {booking_id} not found"}
        if vault["escrow_status"] != "FUNDS_LOCKED":
            return {"success": False, "error": f"Cannot refund escrow in state '{vault['escrow_status']}'"}

        vault["escrow_status"] = "REFUNDED_TO_CUSTOMER"
        vault["refund_reason"] = refund_reason
        vault["refunded_at"] = datetime.now().isoformat()

        return {
            "success": True,
            "booking_id": booking_id,
            "refunded_amount": vault["gross_amount"],
            "status": "REFUNDED_TO_CUSTOMER",
            "message": "Full refund initiated to original payment source."
        }


# Global singleton instance
escrow_payment_gateway_service = EscrowPaymentGatewayService()
