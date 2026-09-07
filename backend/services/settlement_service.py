"""
FIXCONNECT - Escrow & Technician Payout Settlement Service (backend/services/settlement_service.py)
Calculates technician earnings, platform service splits, 1% TDS deduction,
and weekly payout ledger for Vijayawada electronics repair partners.
STRICT ZERO EXTERNAL API DEPENDENCY.
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple, Any


class PayoutStatus:
    PENDING_ESCROW = "PENDING_ESCROW"
    HELD_IN_DISPUTE = "HELD_IN_DISPUTE"
    CLEARED_FOR_PAYOUT = "CLEARED_FOR_PAYOUT"
    DISBURSED = "DISBURSED"


class SettlementRecord:
    def __init__(
        self,
        settlement_id: str,
        booking_id: str,
        technician_id: int,
        gross_collected: float,
        is_repair_deferred: bool = False,
        status: str = PayoutStatus.CLEARED_FOR_PAYOUT
    ):
        self.settlement_id = settlement_id
        self.booking_id = booking_id
        self.technician_id = technician_id
        self.gross_collected = float(gross_collected)
        self.is_repair_deferred = is_repair_deferred
        self.status = status
        self.created_at = datetime.now(timezone.utc).isoformat()

        # Compute split
        if self.is_repair_deferred:
            # Inspection fee only: Technician gets 100% of the ₹199 fee
            self.technician_share = self.gross_collected
            self.platform_fee = 0.0
            self.tds_withheld = round(self.technician_share * 0.01, 2)
            self.net_payout = round(self.technician_share - self.tds_withheld, 2)
        else:
            # Full repair: 85% technician share, 15% platform commission
            self.technician_share = round(self.gross_collected * 0.85, 2)
            self.platform_fee = round(self.gross_collected * 0.15, 2)
            self.tds_withheld = round(self.technician_share * 0.01, 2)
            self.net_payout = round(self.technician_share - self.tds_withheld, 2)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "settlement_id": self.settlement_id,
            "booking_id": self.booking_id,
            "technician_id": self.technician_id,
            "gross_collected": self.gross_collected,
            "is_repair_deferred": self.is_repair_deferred,
            "technician_share": self.technician_share,
            "platform_commission_15": self.platform_fee,
            "tds_withheld_1_percent": self.tds_withheld,
            "net_payout_amount": self.net_payout,
            "status": self.status,
            "created_at": self.created_at
        }


class SettlementService:
    """
    Platform Escrow, Split & Banking Disbursement Ledger.
    """

    _records: Dict[str, SettlementRecord] = {}

    @classmethod
    def record_booking_completion(
        cls,
        booking_id: str,
        technician_id: int,
        gross_amount: float,
        is_deferred: bool = False
    ) -> Dict[str, Any]:
        """Calculates settlement upon job completion and locks into payout queue."""
        seq = len(cls._records) + 1
        st_id = f"SET-{datetime.now(timezone.utc).strftime('%Y%m')}-{seq:04d}"

        record = SettlementRecord(
            settlement_id=st_id,
            booking_id=booking_id,
            technician_id=technician_id,
            gross_collected=gross_amount,
            is_repair_deferred=is_deferred
        )

        cls._records[st_id] = record
        return record.to_dict()

    @classmethod
    def get_technician_statement(cls, technician_id: int) -> Dict[str, Any]:
        """Returns full financial ledger statement for technician."""
        tech_records = [r for r in cls._records.values() if r.technician_id == technician_id]

        total_gross = sum(r.gross_collected for r in tech_records)
        total_net = sum(r.net_payout for r in tech_records)
        total_tds = sum(r.tds_withheld for r in tech_records)

        return {
            "technician_id": technician_id,
            "total_settlements": len(tech_records),
            "gross_billings_inr": round(total_gross, 2),
            "net_payouts_inr": round(total_net, 2),
            "total_tds_deducted_inr": round(total_tds, 2),
            "recent_settlements": [r.to_dict() for r in tech_records[-10:]]
        }
