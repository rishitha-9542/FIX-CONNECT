"""
FIXCONNECT - Comprehensive Dispute Resolution & Arbitration Service (backend/services/dispute_service.py)
Handles customer complaints, technician mediation, evidence review,
SLA tracking, escrow holds, warranty claims, and settlement arbitration.
Persists to SQLAlchemy when inside an application context, with standalone fallback.
"""

from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple, Any
import uuid
from flask import has_app_context
from backend.extensions import db
from backend.models.dispute import Dispute, DisputeEvidence, DisputeMessage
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
    """In-memory data carrier for standalone invocations outside Flask app context."""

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
        return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()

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
    Persists claims, evidence chains, mediation logs, and rulings to SQLAlchemy.
    """

    _disputes: Dict[str, DisputeRecord] = {}

    @staticmethod
    def _sla_deadline_for(severity: str) -> str:
        hours = 12 if str(severity).upper() in {"HIGH", "CRITICAL"} else 48
        return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()

    @classmethod
    def _next_dispute_id(cls, in_db: bool) -> str:
        prefix = f"DSP-{datetime.now(timezone.utc).strftime('%Y%m')}"
        if in_db:
            seq = db.session.query(Dispute).count() + 1
            candidate = f"{prefix}-{seq:04d}"
            while db.session.get(Dispute, candidate) is not None:
                candidate = f"{prefix}-{uuid.uuid4().hex[:6].upper()}"
            return candidate
        seq = len(cls._disputes) + 1
        candidate = f"{prefix}-{seq:04d}"
        while candidate in cls._disputes:
            seq += 1
            candidate = f"{prefix}-{seq:04d}"
        return candidate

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
        """Files a new dispute, records initial evidence, and initiates SLA clock."""
        if not booking_id or not customer_id or not title:
            return False, "Booking ID, customer ID, and dispute title are required"

        in_db = has_app_context()
        dispute_id = cls._next_dispute_id(in_db=in_db)
        sla_deadline = cls._sla_deadline_for(severity)

        if in_db:
            dispute = Dispute(
                id=dispute_id,
                booking_id=str(booking_id),
                customer_id=int(customer_id),
                technician_id=int(technician_id) if technician_id is not None else None,
                dispute_type=dispute_type,
                title=title.strip(),
                description=(description or "").strip(),
                claimed_amount=float(claimed_amount or 0.0),
                severity=str(severity).upper(),
                status=DisputeStatus.FILED,
                sla_deadline=sla_deadline,
            )
            db.session.add(dispute)
            db.session.flush()

            for idx, ev in enumerate(initial_evidence or [], start=1):
                db.session.add(DisputeEvidence(
                    dispute_id=dispute.id,
                    evidence_code=ev.get("evidence_id") or f"EVD-{idx:03d}",
                    uploader_role=ev.get("uploader_role", "CUSTOMER"),
                    uploader_id=int(ev.get("uploader_id", customer_id)),
                    evidence_type=ev.get("evidence_type", "PHOTO"),
                    title=ev.get("title", "Initial Evidence"),
                    uri=ev.get("uri", ""),
                    notes=ev.get("notes", ""),
                    uploaded_at=ev.get("uploaded_at") or datetime.now(timezone.utc).isoformat(),
                ))

            db.session.commit()
            payload = dispute.to_dict()
        else:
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
                sla_deadline=sla_deadline,
                evidence=initial_evidence or []
            )
            cls._disputes[dispute_id] = record
            payload = record.to_dict()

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
                "claimed_amount": float(claimed_amount or 0.0),
                "severity": severity,
                "sla_deadline": sla_deadline
            },
            severity=AuditSeverity.WARNING
        )

        return True, payload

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
        if has_app_context():
            dispute = db.session.get(Dispute, dispute_id)
            if not dispute:
                return False, f"Dispute '{dispute_id}' not found"
            next_idx = len(dispute.evidence_items) + 1
            ev = DisputeEvidence(
                dispute_id=dispute.id,
                evidence_code=f"EVD-{next_idx:03d}",
                uploader_role=uploader_role,
                uploader_id=int(uploader_id),
                evidence_type=evidence_type,
                title=title,
                uri=file_path_or_url,
                notes=notes,
                uploaded_at=datetime.now(timezone.utc).isoformat(),
            )
            db.session.add(ev)
            db.session.commit()
            evidence_item = ev.to_dict()
        else:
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
        if has_app_context():
            dispute = db.session.get(Dispute, dispute_id)
            if not dispute:
                return False, f"Dispute '{dispute_id}' not found"
            next_idx = len(dispute.messages) + 1
            msg = DisputeMessage(
                dispute_id=dispute.id,
                message_code=f"MSG-{next_idx:04d}",
                sender_role=sender_role,
                sender_id=int(sender_id),
                sender_name=sender_name,
                message=message.strip(),
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            db.session.add(msg)
            if dispute.status == DisputeStatus.FILED:
                dispute.status = DisputeStatus.UNDER_MEDIATION
            db.session.commit()
            return True, msg.to_dict()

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
        Finalizes dispute arbitration, records settlement terms,
        and applies reliability penalty points if technician was deficient.
        """
        resolved_at = datetime.now(timezone.utc).isoformat()
        refund_val = float(refund_customer_amount or 0.0)
        penalty_val = int(technician_penalty_points or 0)
        settlement = {
            "resolved_at": resolved_at,
            "arbitrator_id": admin_id,
            "decision": decision,
            "refund_to_customer": refund_val,
            "technician_penalty_deduction": penalty_val,
            "arbitration_notes": arbitration_notes,
            "is_closed": True
        }

        if has_app_context():
            dispute = db.session.get(Dispute, dispute_id)
            if not dispute:
                return False, f"Dispute '{dispute_id}' not found"
            dispute.settlement_decision = decision
            dispute.refund_to_customer = refund_val
            dispute.technician_penalty_deduction = penalty_val
            dispute.arbitration_notes = arbitration_notes
            dispute.resolved_by_admin_id = admin_id
            dispute.resolved_at = resolved_at
            dispute.status = DisputeStatus.SETTLED if refund_val > 0 else DisputeStatus.DISMISSED
            tech_id = dispute.technician_id
            db.session.commit()
            payload = dispute.to_dict()
        else:
            dispute = cls._disputes.get(dispute_id)
            if not dispute:
                return False, f"Dispute '{dispute_id}' not found"
            dispute.settlement = settlement
            dispute.status = DisputeStatus.SETTLED if refund_val > 0 else DisputeStatus.DISMISSED
            tech_id = dispute.technician_id
            payload = dispute.to_dict()

        if penalty_val > 0 and tech_id:
            try:
                from backend.services.reliability_service import ReliabilityService
                ReliabilityService.apply_penalty(
                    tech_id,
                    penalty_val,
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

        return True, payload

    @classmethod
    def get_dispute(cls, dispute_id: str) -> Optional[Dict[str, Any]]:
        if has_app_context():
            record = db.session.get(Dispute, dispute_id)
            return record.to_dict() if record else None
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
        if has_app_context():
            query = Dispute.query
            if customer_id is not None:
                query = query.filter_by(customer_id=customer_id)
            if technician_id is not None:
                query = query.filter_by(technician_id=technician_id)
            if status:
                query = query.filter_by(status=status)
            if dispute_type:
                query = query.filter_by(dispute_type=dispute_type)
            return [d.to_dict() for d in query.order_by(Dispute.created_at.desc()).all()]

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
        if has_app_context():
            all_disputes = Dispute.query.all()
            total = len(all_disputes)
            active = sum(1 for d in all_disputes if d.status not in (DisputeStatus.SETTLED, DisputeStatus.DISMISSED))
            settled = sum(1 for d in all_disputes if d.status == DisputeStatus.SETTLED)
            total_refunded = sum(float(d.refund_to_customer or 0.0) for d in all_disputes)
        else:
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
