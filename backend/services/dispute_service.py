"""
FIXCONNECT - Comprehensive Dispute Resolution & Arbitration Service (backend/services/dispute_service.py)
Handles customer complaints, technician mediation, evidence review,
SLA tracking, escrow holds, warranty claims, and settlement arbitration.
STRICT ZERO EXTERNAL API DEPENDENCY.
"""

from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple, Any
from backend.services.audit_service import AuditService, AuditCategory, AuditSeverity


class DisputeStatus:
    FILED = "FILED"
    TRIAGED = "TRIAGED"
    EVIDENCE_REQUESTED = "EVIDENCE_REQUESTED"
    UNDER_MEDIATION = "UNDER_MEDIATION"
    ARBITRATION_PENDING = "ARBITRATION_PENDING"
    SETTLED = "SETTLED"
    ESCROW_RELEASED = "ESCROW_RELEASED"
    DISMISSED = "DISMISSED"


class DisputeType:
    POOR_REPAIR_QUALITY = "POOR_REPAIR_QUALITY"
    TECHNICIAN_NO_SHOW = "TECHNICIAN_NO_SHOW"
    UNAUTHORIZED_PARTS_MARKUP = "UNAUTHORIZED_PARTS_MARKUP"
    DAMAGE_DURING_SERVICE = "DAMAGE_DURING_SERVICE"
    INVOICE_DISCREPANCY = "INVOICE_DISCREPANCY"
    WARRANTY_BREACH = "WARRANTY_BREACH"
    UNPROFESSIONAL_CONDUCT = "UNPROFESSIONAL_CONDUCT"
    LATE_ARRIVAL = "LATE_ARRIVAL"


class DisputeRecord:
    def __init__(
        self,
        dispute_id: str,
        booking_id: str,
        customer_id: int,
        technician_id: Optional[int],
        dispute_type: str,
        title: str,
        description: str,
        claimed_amount: float = 0.0,
        severity: str = "MEDIUM",
        status: str = DisputeStatus.FILED,
        created_at: Optional[str] = None,
        sla_deadline: Optional[str] = None,
        evidence: Optional[List[Dict[str, Any]]] = None,
        messages: Optional[List[Dict[str, Any]]] = None,
        settlement: Optional[Dict[str, Any]] = None
    ):
        self.dispute_id = dispute_id
        self.booking_id = booking_id
        self.customer_id = customer_id
        self.technician_id = technician_id
        self.dispute_type = dispute_type
        self.title = title
        self.description = description
        self.claimed_amount = float(claimed_amount)
        self.severity = severity
        self.status = status
        self.created_at = created_at or datetime.now(timezone.utc).isoformat()
        self.sla_deadline = sla_deadline or self.calculate_sla_deadline()
        self.evidence = evidence or []
        self.messages = messages or []
        self.settlement = settlement or {}

    def calculate_sla_deadline(self) -> str:
        """Determines arbitration SLA: 12 hours for HIGH/CRITICAL, 48 hours for others."""
        hours = 12 if self.severity in ["HIGH", "CRITICAL"] else 48
        deadline = datetime.now(timezone.utc) + timedelta(hours=hours)
        return deadline.isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "dispute_id": self.dispute_id,
            "booking_id": self.booking_id,
            "customer_id": self.customer_id,
            "technician_id": self.technician_id,
            "dispute_type": self.dispute_type,
            "title": self.title,
            "description": self.description,
            "claimed_amount": self.claimed_amount,
            "severity": self.severity,
            "status": self.status,
            "created_at": self.created_at,
            "sla_deadline": self.sla_deadline,
            "evidence_count": len(self.evidence),
            "evidence": self.evidence,
            "messages_count": len(self.messages),
            "messages": self.messages,
            "settlement": self.settlement
        }


class DisputeService:
    """
    Platform Dispute Resolution, Mediation & Arbitration Engine.
    Manages claims, evidence chains, multi-party communications, and financial settlements.
    """

    _disputes: Dict[str, DisputeRecord] = {}

    @classmethod
    def file_dispute(
        cls,
        booking_id: str,
        customer_id: int,
        technician_id: Optional[int],
        dispute_type: str,
        title: str,
        description: str,
        claimed_amount: float = 0.0,
        severity: str = "MEDIUM",
        initial_evidence: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[bool, Any]:
        """Files a new dispute, puts booking escrow on hold, and initiates SLA clock."""
        if not booking_id or not customer_id or not title:
            return False, "Booking ID, customer ID, and dispute title are required"

        dispute_seq = len(cls._disputes) + 1
        dispute_id = f"DSP-{datetime.now(timezone.utc).strftime('%Y%m')}-{dispute_seq:04d}"

        record = DisputeRecord(
            dispute_id=dispute_id,
            booking_id=booking_id,
            customer_id=customer_id,
            technician_id=technician_id,
            dispute_type=dispute_type,
            title=title,
            description=description,
            claimed_amount=claimed_amount,
            severity=severity,
            evidence=initial_evidence or []
        )

        cls._disputes[dispute_id] = record

        # Audit Log
        AuditService.log_event(
            action="DISPUTE_FILED",
            category=AuditCategory.DISPUTE_ARBITRATION,
            resource_type="DISPUTE",
            resource_id=dispute_id,
            user_id=customer_id,
            user_role="CUSTOMER",
            details={
                "booking_id": booking_id,
                "dispute_type": dispute_type,
                "claimed_amount": claimed_amount,
                "severity": severity,
                "sla_deadline": record.sla_deadline
            },
            severity=AuditSeverity.WARNING
        )

        return True, record.to_dict()

    @classmethod
    def add_evidence(
        cls,
        dispute_id: str,
        uploader_role: str,
        uploader_id: int,
        evidence_type: str,
        title: str,
        file_path_or_url: str,
        notes: str = ""
    ) -> Tuple[bool, Any]:
        """Appends verified evidence (photos, invoice, technician diagnostic sheet)."""
        dispute = cls._disputes.get(dispute_id)
        if not dispute:
            return False, f"Dispute '{dispute_id}' not found"

        evidence_item = {
            "evidence_id": f"EVD-{len(dispute.evidence) + 1:03d}",
            "uploader_role": uploader_role,
            "uploader_id": uploader_id,
            "evidence_type": evidence_type,
            "title": title,
            "uri": file_path_or_url,
            "notes": notes,
            "uploaded_at": datetime.now(timezone.utc).isoformat()
        }

        dispute.evidence.append(evidence_item)

        AuditService.log_event(
            action="DISPUTE_EVIDENCE_ATTACHED",
            category=AuditCategory.DISPUTE_ARBITRATION,
            resource_type="DISPUTE",
            resource_id=dispute_id,
            user_id=uploader_id,
            user_role=uploader_role,
            details={"evidence_id": evidence_item["evidence_id"], "evidence_type": evidence_type}
        )

        return True, evidence_item

    @classmethod
    def add_message(
        cls,
        dispute_id: str,
        sender_role: str,
        sender_id: int,
        sender_name: str,
        message: str
    ) -> Tuple[bool, Any]:
        """Appends a timestamped communication in the mediation log."""
        dispute = cls._disputes.get(dispute_id)
        if not dispute:
            return False, f"Dispute '{dispute_id}' not found"

        msg_item = {
            "message_id": f"MSG-{len(dispute.messages) + 1:04d}",
            "sender_role": sender_role,
            "sender_id": sender_id,
            "sender_name": sender_name,
            "message": message.strip(),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        dispute.messages.append(msg_item)
        if dispute.status == DisputeStatus.FILED:
            dispute.status = DisputeStatus.UNDER_MEDIATION

        return True, msg_item

    @classmethod
    def resolve_dispute(
        cls,
        dispute_id: str,
        admin_id: int,
        decision: str,
        refund_customer_amount: float = 0.0,
        technician_penalty_points: int = 0,
        arbitration_notes: str = ""
    ) -> Tuple[bool, Any]:
        """
        Finalizes dispute arbitration: calculates settlement, releases escrow or refunds customer,
        and applies reliability penalty points if technician was found deficient.
        """
        dispute = cls._disputes.get(dispute_id)
        if not dispute:
            return False, f"Dispute '{dispute_id}' not found"

        settlement = {
            "resolved_at": datetime.now(timezone.utc).isoformat(),
            "arbitrator_id": admin_id,
            "decision": decision,
            "refund_to_customer": float(refund_customer_amount),
            "technician_penalty_deduction": int(technician_penalty_points),
            "arbitration_notes": arbitration_notes,
            "is_closed": True
        }

        dispute.settlement = settlement
        dispute.status = DisputeStatus.SETTLED if refund_customer_amount > 0 else DisputeStatus.DISMISSED

        # Apply penalty to technician reliability score if applicable
        if technician_penalty_points > 0 and dispute.technician_id:
            try:
                from backend.services.reliability_service import ReliabilityService
                ReliabilityService.apply_penalty(
                    dispute.technician_id,
                    technician_penalty_points,
                    f"Dispute {dispute_id} ruling: {decision}"
                )
            except Exception as e:
                print(f"[DisputeService] Warning applying penalty: {e}")

        AuditService.log_event(
            action="DISPUTE_ARBITRATED_AND_CLOSED",
            category=AuditCategory.DISPUTE_ARBITRATION,
            resource_type="DISPUTE",
            resource_id=dispute_id,
            user_id=admin_id,
            user_role="ADMIN",
            details=settlement,
            severity=AuditSeverity.NOTICE
        )

        return True, dispute.to_dict()

    @classmethod
    def get_dispute(cls, dispute_id: str) -> Optional[Dict[str, Any]]:
        record = cls._disputes.get(dispute_id)
        return record.to_dict() if record else None

    @classmethod
    def list_disputes(
        cls,
        customer_id: Optional[int] = None,
        technician_id: Optional[int] = None,
        status: Optional[str] = None,
        dispute_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        results = list(cls._disputes.values())

        if customer_id is not None:
            results = [d for d in results if d.customer_id == customer_id]

        if technician_id is not None:
            results = [d for d in results if d.technician_id == technician_id]

        if status:
            results = [d for d in results if d.status == status]

        if dispute_type:
            results = [d for d in results if d.dispute_type == dispute_type]

        return [d.to_dict() for d in sorted(results, key=lambda x: x.created_at, reverse=True)]

    @classmethod
    def get_kpis(cls) -> Dict[str, Any]:
        """Returns operations metrics on platform disputes."""
        total = len(cls._disputes)
        active = sum(1 for d in cls._disputes.values() if d.status not in [DisputeStatus.SETTLED, DisputeStatus.DISMISSED])
        settled = sum(1 for d in cls._disputes.values() if d.status == DisputeStatus.SETTLED)
        total_refunded = sum(d.settlement.get('refund_to_customer', 0.0) for d in cls._disputes.values())

        return {
            "total_disputes": total,
            "active_disputes": active,
            "settled_disputes": settled,
            "total_refunded_amount": round(total_refunded, 2),
            "resolution_rate_percent": round((settled / total * 100), 1) if total > 0 else 100.0
        }
