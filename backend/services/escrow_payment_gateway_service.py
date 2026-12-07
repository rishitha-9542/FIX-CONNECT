"""
FixConnect - Multi-Party Escrow Payment Gateway & Dispute Hold Service
Manages secure payment custody during appliance repair lifecycle:
- Locks customer payment in escrow vault upon job commencement
- Computes platform commission (15%), technician share (85%), statutory TDS 194C (1%), and GST (18%)
- Releases funds to technician wallet upon verified 4-digit OTP completion handshake
- Processes dispute holds and refunds with SQLAlchemy persistence when running in app context.
"""

import hashlib
import hmac
import secrets
from datetime import datetime
from typing import Dict, List, Any, Optional
from flask import has_app_context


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
        self.escrow_vaults: Dict[Any, Dict[str, Any]] = {}
        self.transaction_ledger: List[Dict[str, Any]] = []

    @staticmethod
    def _hash_otp(booking_id: Any, otp_code: str) -> str:
        payload = f"{booking_id}:{str(otp_code).strip()}".encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    @staticmethod
    def _generate_otp_code() -> str:
        return f"{secrets.randbelow(10000):04d}"

    def _persist_vault(self, record: Dict[str, Any], otp_hash: Optional[str] = None) -> None:
        if not has_app_context():
            return
        from backend.extensions import db
        from backend.models.escrow import EscrowVault

        key = str(record["booking_id"])
        row = db.session.get(EscrowVault, key)
        if row is None:
            row = EscrowVault(
                booking_id=key,
                customer_id=int(record["customer_id"]),
                technician_id=int(record["technician_id"]),
                gross_amount=record["gross_amount"],
                taxable_base=record["taxable_base"],
                gst_collected=record["gst_collected"],
                platform_commission=record["platform_commission"],
                technician_gross=record["technician_gross"],
                tds_194c_withheld=record["tds_194c_withheld"],
                technician_net_payable=record["technician_net_payable"],
                payment_method=record["payment_method"],
                escrow_status=record["escrow_status"],
                handshake_otp_hash=otp_hash or "",
                dispute_hold=bool(record.get("dispute_hold", False)),
                dispute_reason=record.get("dispute_reason"),
                refund_reason=record.get("refund_reason"),
                settlement_tx_id=record.get("settlement_tx_id"),
                deposit_timestamp=record["deposit_timestamp"],
                released_timestamp=record.get("released_timestamp"),
                refunded_at=record.get("refunded_at"),
            )
            db.session.add(row)
        else:
            row.escrow_status = record["escrow_status"]
            row.dispute_hold = bool(record.get("dispute_hold", False))
            row.dispute_reason = record.get("dispute_reason")
            row.refund_reason = record.get("refund_reason")
            row.settlement_tx_id = record.get("settlement_tx_id")
            row.released_timestamp = record.get("released_timestamp")
            row.refunded_at = record.get("refunded_at")
            if otp_hash:
                row.handshake_otp_hash = otp_hash
        db.session.commit()

    def _load_vault_and_hash(self, booking_id: Any) -> tuple:
        if has_app_context():
            from backend.extensions import db
            from backend.models.escrow import EscrowVault

            row = db.session.get(EscrowVault, str(booking_id))
            if row is not None:
                data = row.to_dict()
                self.escrow_vaults[booking_id] = data
                return data, row.handshake_otp_hash
            return None, None
        vault = self.escrow_vaults.get(booking_id) or self.escrow_vaults.get(str(booking_id))
        if vault is None:
            return None, None
        return vault, vault.get("_otp_hash")

    def list_vaults(self) -> List[Dict[str, Any]]:
        if has_app_context():
            from backend.models.escrow import EscrowVault
            rows = EscrowVault.query.order_by(EscrowVault.created_at.desc()).all()
            return [r.to_dict() for r in rows]
        return [
            {k: v for k, v in rec.items() if k != "_otp_hash"}
            for rec in self.escrow_vaults.values()
        ]

    def get_vault(self, booking_id: Any) -> Optional[Dict[str, Any]]:
        vault, _ = self._load_vault_and_hash(booking_id)
        if not vault:
            return None
        return {k: v for k, v in vault.items() if k != "_otp_hash"}

    def initiate_escrow_deposit(
        self,
        booking_id: Any,
        customer_id: int,
        technician_id: int,
        gross_invoice_amount: float,
        payment_method: str = "UPI_PHONEPE",
        handshake_otp: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Deposits and locks customer payment into escrow vault.
        Splits gross invoice into platform fee, technician payout, GST, and TDS.
        """
        taxable_base = round(gross_invoice_amount / (1.0 + self.GST_RATE), 2)
        gst_collected = round(gross_invoice_amount - taxable_base, 2)
        platform_fee = round(taxable_base * self.PLATFORM_COMMISSION_PCT, 2)
        technician_gross = round(taxable_base * self.TECHNICIAN_SHARE_PCT, 2)
        tds_withheld = round(technician_gross * self.TDS_194C_RATE, 2)
        technician_net_payout = round(technician_gross - tds_withheld, 2)

        raw_otp = str(handshake_otp).strip() if handshake_otp else self._generate_otp_code()
        otp_hash = self._hash_otp(booking_id, raw_otp)

        escrow_record = {
            "booking_id": booking_id,
            "customer_id": customer_id,
            "technician_id": technician_id,
            "gross_amount": round(float(gross_invoice_amount), 2),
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
            "dispute_hold": False,
            "dispute_reason": None,
            "refund_reason": None,
            "refunded_at": None,
            "settlement_tx_id": None,
        }

        if not has_app_context():
            escrow_record["_otp_hash"] = otp_hash
        self.escrow_vaults[booking_id] = escrow_record
        self._persist_vault(escrow_record, otp_hash=otp_hash)

        response = {k: v for k, v in escrow_record.items() if k != "_otp_hash"}
        if has_app_context():
            response["handshake_otp_issued"] = raw_otp
        return response

    def set_dispute_hold(self, booking_id: Any, hold: bool = True, reason: str = "") -> Dict[str, Any]:
        """Places or releases a supervisor dispute freeze on a locked escrow vault."""
        vault, otp_hash = self._load_vault_and_hash(booking_id)
        if not vault:
            return {"success": False, "error": f"Escrow vault for booking {booking_id} not found"}
        if vault["escrow_status"] != "FUNDS_LOCKED":
            return {"success": False, "error": f"Cannot alter dispute hold when status is '{vault['escrow_status']}'"}

        vault["dispute_hold"] = bool(hold)
        vault["dispute_reason"] = reason or ("Placed under supervisor audit hold" if hold else None)
        self._persist_vault(vault, otp_hash=otp_hash)
        return {
            "success": True,
            "booking_id": booking_id,
            "dispute_hold": vault["dispute_hold"],
            "dispute_reason": vault["dispute_reason"],
            "escrow_status": vault["escrow_status"],
        }

    def release_escrow_to_technician(
        self,
        booking_id: Any,
        completion_otp: str,
        expected_otp: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Releases locked funds from escrow into technician bank/UPI wallet
        upon successful customer OTP verification handshake.
        """
        vault, stored_otp_hash = self._load_vault_and_hash(booking_id)
        if not vault:
            return {"success": False, "error": f"Escrow vault for booking {booking_id} not found"}
        if vault["escrow_status"] != "FUNDS_LOCKED":
            return {"success": False, "error": f"Escrow is in state '{vault['escrow_status']}', cannot release"}
        if vault.get("dispute_hold"):
            return {"success": False, "error": "Escrow is under dispute hold. Requires admin arbitration."}

        candidate = str(completion_otp or "").strip()
        if expected_otp is not None:
            otp_valid = hmac.compare_digest(candidate, str(expected_otp).strip())
        elif stored_otp_hash:
            otp_valid = hmac.compare_digest(self._hash_otp(booking_id, candidate), stored_otp_hash)
        else:
            otp_valid = False

        if not otp_valid:
            return {"success": False, "error": "Invalid completion OTP. Customer handshake failed."}

        tx_id = f"TXN-ESC-{booking_id}"
        vault["escrow_status"] = "SETTLED_RELEASED"
        vault["released_timestamp"] = datetime.now().isoformat()
        vault["settlement_tx_id"] = tx_id
        self._persist_vault(vault, otp_hash=stored_otp_hash)

        ledger_entry = {
            "transaction_id": tx_id,
            "booking_id": booking_id,
            "technician_id": vault["technician_id"],
            "disbursed_amount_inr": vault["technician_net_payable"],
            "tds_remitted_inr": vault["tds_194c_withheld"],
            "platform_fee_inr": vault["platform_commission"],
            "settled_at": vault["released_timestamp"],
        }
        self.transaction_ledger.append(ledger_entry)

        return {
            "success": True,
            "booking_id": booking_id,
            "transaction_id": tx_id,
            "payout_amount": vault["technician_net_payable"],
            "technician_id": vault["technician_id"],
            "status": "SETTLED_RELEASED",
            "message": "Payment released to technician wallet successfully.",
        }

    def process_customer_refund(self, booking_id: Any, refund_reason: str) -> Dict[str, Any]:
        """Processes instant 100% refund to customer source account."""
        vault, stored_otp_hash = self._load_vault_and_hash(booking_id)
        if not vault:
            return {"success": False, "error": f"Escrow vault for booking {booking_id} not found"}
        if vault["escrow_status"] != "FUNDS_LOCKED":
            return {"success": False, "error": f"Cannot refund escrow in state '{vault['escrow_status']}'"}

        vault["escrow_status"] = "REFUNDED_TO_CUSTOMER"
        vault["refund_reason"] = refund_reason
        vault["refunded_at"] = datetime.now().isoformat()
        vault["dispute_hold"] = False
        self._persist_vault(vault, otp_hash=stored_otp_hash)

        return {
            "success": True,
            "booking_id": booking_id,
            "refunded_amount": vault["gross_amount"],
            "status": "REFUNDED_TO_CUSTOMER",
            "message": "Full refund initiated to original payment source.",
        }


# Global singleton instance
escrow_payment_gateway_service = EscrowPaymentGatewayService()
