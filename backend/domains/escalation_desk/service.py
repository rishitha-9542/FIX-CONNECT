"""
FIXCONNECT - Escalation Desk Business Service
"""

import uuid

from backend.domains.escalation_desk.models import (
    GoodwillCompensation,
    GrievanceRootCause,
    GrievanceTicket,
    RegulatoryNoticeTracker,
)
from backend.domains.escalation_desk.validators import (
    MAX_GOODWILL_CAP_BY_SEVERITY,
    VALID_RCA_CATEGORIES,
    EscalationDeskError,
    validate_ticket_payload,
)
from backend.extensions import db


class EscalationDeskService:

    @staticmethod
    def get_overview() -> dict:
        tickets = GrievanceTicket.query.order_by(GrievanceTicket.id.desc()).limit(50).all()
        credits = GoodwillCompensation.query.order_by(GoodwillCompensation.id.desc()).limit(50).all()
        notices = RegulatoryNoticeTracker.query.order_by(RegulatoryNoticeTracker.id.desc()).limit(50).all()
        return {
            'kpis': {
                'open_grievances': sum(1 for t in tickets if t.status != 'RESOLVED'),
                'p1_tickets': sum(1 for t in tickets if t.severity == 'P1' and t.status != 'RESOLVED'),
                'goodwill_disbursed_inr': round(sum(float(c.amount_inr) for c in credits), 2),
                'pending_regulatory_notices': sum(1 for n in notices if not n.responded),
            },
            'tickets': [t.to_dict() for t in tickets],
            'goodwill_credits': [c.to_dict() for c in credits],
            'regulatory_notices': [n.to_dict() for n in notices],
        }

    @staticmethod
    def file_ticket(payload: dict) -> dict:
        data = validate_ticket_payload(payload)
        ticket = GrievanceTicket(
            ticket_ref=f"GRV-{uuid.uuid4().hex[:10].upper()}",
            booking_id=data['booking_id'],
            customer_id=data['customer_id'],
            channel=data['channel'],
            severity=data['severity'],
            summary=data['summary'],
            status='OPEN',
        )
        db.session.add(ticket)
        db.session.commit()
        return ticket.to_dict()

    @staticmethod
    def grant_goodwill(ticket_id: int, amount_inr: float, admin_id: int) -> dict:
        ticket = db.session.get(GrievanceTicket, ticket_id)
        if not ticket:
            raise EscalationDeskError("Grievance ticket not found", 404)
        cap = MAX_GOODWILL_CAP_BY_SEVERITY.get(ticket.severity, 500.0)
        amt = float(amount_inr)
        if amt <= 0 or amt > cap:
            raise EscalationDeskError(f"Goodwill amount INR {amt} exceeds {ticket.severity} limit of INR {cap}", 422)
        credit = GoodwillCompensation(
            voucher_ref=f"GWC-{uuid.uuid4().hex[:10].upper()}",
            ticket_id=ticket.id,
            customer_id=ticket.customer_id,
            amount_inr=round(amt, 2),
            approved_by_admin_id=admin_id,
        )
        ticket.status = 'UNDER_REVIEW'
        db.session.add(credit)
        db.session.commit()
        return credit.to_dict()

    @staticmethod
    def resolve_with_rca(ticket_id: int, category: str, corrective_action: str) -> dict:
        ticket = db.session.get(GrievanceTicket, ticket_id)
        if not ticket:
            raise EscalationDeskError("Grievance ticket not found", 404)
        cat = str(category or '').upper().strip()
        if cat not in VALID_RCA_CATEGORIES or len(str(corrective_action or '').strip()) < 5:
            raise EscalationDeskError("Valid RCA category and corrective_action required", 400)
        rca = GrievanceRootCause(
            rca_ref=f"RCA-{uuid.uuid4().hex[:10].upper()}",
            ticket_id=ticket.id,
            category=cat,
            corrective_action=str(corrective_action).strip()[:240],
        )
        ticket.status = 'RESOLVED'
        notices = RegulatoryNoticeTracker.query.filter_by(ticket_id=ticket.id, responded=False).all()
        for n in notices:
            n.responded = True
        db.session.add(rca)
        db.session.commit()
        return {'ticket': ticket.to_dict(), 'rca': rca.to_dict()}

    @staticmethod
    def attach_regulatory_notice(ticket_id: int, authority_name: str, due_date_iso: str) -> dict:
        ticket = db.session.get(GrievanceTicket, ticket_id)
        if not ticket:
            raise EscalationDeskError("Grievance ticket not found", 404)
        notice = RegulatoryNoticeTracker(
            notice_ref=f"REG-{uuid.uuid4().hex[:10].upper()}",
            ticket_id=ticket.id,
            authority_name=str(authority_name or 'National Consumer Helpline')[:80],
            response_due_date=str(due_date_iso)[:10],
            responded=False,
        )
        ticket.severity = 'P1'
        db.session.add(notice)
        db.session.commit()
        return notice.to_dict()
