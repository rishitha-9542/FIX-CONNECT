"""
FIXCONNECT - Settlement Disputes Business Service
"""

import uuid

from backend.domains.settlement_disputes.models import (
    DisputeAuditLog,
    DisputeEvidenceAttachment,
    PayoutDisputeTicket,
    SettlementAdjustmentEntry,
)
from backend.domains.settlement_disputes.validators import (
    SettlementDisputeError,
    validate_dispute_payload,
)
from backend.extensions import db


class SettlementDisputesService:

    @staticmethod
    def get_overview() -> dict:
        tickets = PayoutDisputeTicket.query.order_by(PayoutDisputeTicket.id.desc()).limit(50).all()
        adjs = SettlementAdjustmentEntry.query.order_by(SettlementAdjustmentEntry.id.desc()).limit(50).all()
        return {
            'kpis': {
                'open_disputes': sum(1 for t in tickets if t.status in ('OPEN', 'UNDER_AUDIT')),
                'approved_credits': sum(1 for t in tickets if t.status == 'APPROVED_CREDIT'),
                'rejected_disputes': sum(1 for t in tickets if t.status == 'REJECTED'),
                'total_credited_inr': round(sum(float(a.amount_inr) for a in adjs), 2),
            },
            'tickets': [t.to_dict() for t in tickets],
            'adjustments': [a.to_dict() for a in adjs],
        }

    @staticmethod
    def open_dispute(payload: dict) -> dict:
        data = validate_dispute_payload(payload)
        ticket = PayoutDisputeTicket(
            ticket_ref=f"SDP-{uuid.uuid4().hex[:10].upper()}",
            technician_id=data['technician_id'],
            booking_id=data['booking_id'],
            dispute_category=data['dispute_category'],
            claimed_amount_inr=data['claimed_amount_inr'],
            status='OPEN',
        )
        db.session.add(ticket)
        db.session.commit()
        return ticket.to_dict()

    @staticmethod
    def attach_evidence(ticket_id: int, evidence_type: str, notes: str) -> dict:
        ticket = db.session.get(PayoutDisputeTicket, ticket_id)
        if not ticket:
            raise SettlementDisputeError("Dispute ticket not found", 404)
        ev = DisputeEvidenceAttachment(
            evidence_ref=f"EVD-{uuid.uuid4().hex[:10].upper()}",
            ticket_id=ticket.id,
            evidence_type=str(evidence_type or 'RECEIPT').upper()[:32],
            notes=str(notes or 'Supporting proof')[:240],
        )
        ticket.status = 'UNDER_AUDIT'
        db.session.add(ev)
        db.session.commit()
        return ev.to_dict()

    @staticmethod
    def adjudicate(ticket_id: int, approve: bool, approved_amount_inr: float, admin_id: int, decision_note: str = '') -> dict:
        ticket = db.session.get(PayoutDisputeTicket, ticket_id)
        if not ticket:
            raise SettlementDisputeError("Dispute ticket not found", 404)
        if ticket.status in ('APPROVED_CREDIT', 'REJECTED'):
            raise SettlementDisputeError("Dispute ticket already finalized", 422)

        adj_dict = None
        if approve:
            amt = float(approved_amount_inr or ticket.claimed_amount_inr)
            if amt <= 0 or amt > ticket.claimed_amount_inr:
                raise SettlementDisputeError("Approved credit cannot exceed claimed amount", 422)
            ticket.status = 'APPROVED_CREDIT'
            adj = SettlementAdjustmentEntry(
                adj_ref=f"ADJ-{uuid.uuid4().hex[:10].upper()}",
                ticket_id=ticket.id,
                technician_id=ticket.technician_id,
                direction='CREDIT',
                amount_inr=round(amt, 2),
                approved_by_admin_id=admin_id,
            )
            db.session.add(adj)
            db.session.flush()
            adj_dict = adj.to_dict()
        else:
            ticket.status = 'REJECTED'

        db.session.add(DisputeAuditLog(
            audit_ref=f"AUD-{uuid.uuid4().hex[:10].upper()}",
            ticket_id=ticket.id,
            actor_role='ADMIN',
            decision_note=str(decision_note or ('Approved credit' if approve else 'Insufficient evidence'))[:200],
        ))
        db.session.commit()
        return {'ticket': ticket.to_dict(), 'adjustment': adj_dict}
