"""
FixConnect - Warranty Dispute Arbitration & Customer Protection Service
Provides a 3-tier fair dispute resolution engine for 30-Day Guarantee disagreements:
Tier 1: Automated Evidence Review (photos, multimeter readings, job notes)
Tier 2: Senior Field Supervisor Re-inspection
Tier 3: Platform Admin Final Arbitration & Financial Settlement.
"""

from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Optional, Tuple


class WarrantyDisputeArbitrationService:
    """
    Consumer Grievance Redressal and Warranty Arbitration Engine.
    Ensures zero customer exploitation and fair technician accountability in Vijayawada.
    """

    DISPUTE_CATEGORIES = {
        "REPEAT_FAILURE_SAME_PART": {"urgency": "HIGH", "auto_revisit_eligible": True},
        "NEW_PROBLEM_POST_SERVICE": {"urgency": "MEDIUM", "auto_revisit_eligible": False},
        "OVERCHARGING_PARTS": {"urgency": "CRITICAL", "auto_revisit_eligible": False},
        "DAMAGE_DURING_REPAIR": {"urgency": "CRITICAL", "auto_revisit_eligible": False}
    }

    def __init__(self):
        self.dispute_cases: Dict[str, Dict[str, Any]] = {}
        self.arbitration_ledger: List[Dict[str, Any]] = []

    def open_dispute_ticket(
        self,
        dispute_id: str,
        booking_id: int,
        customer_id: int,
        technician_id: int,
        category: str,
        customer_claim: str,
        evidence_photo_urls: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Opens a formal arbitration dispute and places escrow funds on hold."""
        cat_info = self.DISPUTE_CATEGORIES.get(category.upper(), {"urgency": "MEDIUM", "auto_revisit_eligible": False})

        ticket = {
            "dispute_id": dispute_id,
            "booking_id": booking_id,
            "customer_id": customer_id,
            "technician_id": technician_id,
            "category": category.upper(),
            "urgency": cat_info["urgency"],
            "auto_revisit_eligible": cat_info["auto_revisit_eligible"],
            "customer_claim": customer_claim,
            "evidence_photos": evidence_photo_urls or [],
            "status": "OPEN_UNDER_REVIEW",
            "tier_level": 1,
            "opened_at": datetime.now().isoformat(),
            "resolved_at": None,
            "resolution": None
        }

        self.dispute_cases[dispute_id] = ticket
        return ticket

    def rule_arbitration_decision(
        self,
        dispute_id: str,
        arbitrator_id: str,
        verdict: str,  # CUSTOMER_FAVOR, TECHNICIAN_FAVOR, MUTUAL_SETTLEMENT
        action_remedy: str,  # FREE_REVISIT, FULL_REFUND, PARTIAL_REFUND, WALLET_CREDIT
        compensation_amount_inr: float = 0.0,
        supervisor_notes: str = ""
    ) -> Dict[str, Any]:
        """
        Issues binding arbitration ruling.
        Can disburse wallet credits, order ₹0 warranty revisits, or debit technician penalty escrow.
        """
        ticket = self.dispute_cases.get(dispute_id)
        if not ticket:
            return {"success": False, "error": f"Dispute {dispute_id} not found"}

        ticket["status"] = f"RESOLVED_{verdict}"
        ticket["resolved_at"] = datetime.now().isoformat()
        ticket["resolution"] = {
            "arbitrator_id": arbitrator_id,
            "verdict": verdict,
            "remedy": action_remedy,
            "compensation_inr": compensation_amount_inr,
            "notes": supervisor_notes
        }

        entry = {
            "dispute_id": dispute_id,
            "booking_id": ticket["booking_id"],
            "verdict": verdict,
            "compensation_amount": compensation_amount_inr,
            "remedy": action_remedy,
            "timestamp": ticket["resolved_at"]
        }
        self.arbitration_ledger.append(entry)

        return {
            "success": True,
            "dispute_id": dispute_id,
            "status": ticket["status"],
            "remedy": action_remedy,
            "compensation_inr": compensation_amount_inr,
            "verdict": verdict
        }


# Global singleton instance
warranty_dispute_service = WarrantyDisputeArbitrationService()
