"""
FIXCONNECT - B2B Contract SLAs Business Service
"""

import uuid

from backend.domains.b2b_contract_slas.models import (
    B2bMonthlySlaScorecard,
    B2bSlaBreachTicket,
    B2bSlaContractPolicy,
    B2bSlaCreditNote,
)
from backend.domains.b2b_contract_slas.validators import B2bSlaError, compute_sla_scorecard_and_credit
from backend.extensions import db


class B2bContractSlaService:

    @staticmethod
    def get_overview() -> dict:
        policies = B2bSlaContractPolicy.query.order_by(B2bSlaContractPolicy.id.desc()).all()
        cards = B2bMonthlySlaScorecard.query.order_by(B2bMonthlySlaScorecard.id.desc()).limit(50).all()
        credits = B2bSlaCreditNote.query.order_by(B2bSlaCreditNote.id.desc()).limit(50).all()
        return {
            'kpis': {
                'active_contracts': sum(1 for p in policies if p.is_active),
                'scorecards_computed': len(cards),
                'breached_months': sum(1 for c in cards if c.sla_status == 'BREACHED'),
                'sla_credits_issued_inr': round(sum(float(c.credit_amount_inr) for c in credits), 2),
            },
            'policies': [p.to_dict() for p in policies],
            'scorecards': [c.to_dict() for c in cards],
            'credits': [c.to_dict() for c in credits],
        }

    @staticmethod
    def create_policy(payload: dict) -> dict:
        acct = str(payload.get('account_name', '')).strip()
        retainer = float(payload.get('monthly_retainer_inr', 0.0))
        if len(acct) < 2 or retainer <= 0:
            raise B2bSlaError("account_name and positive monthly_retainer_inr required", 400)
        code = str(payload.get('policy_code', '')).upper().strip() or f"BCS-{uuid.uuid4().hex[:6].upper()}"
        pol = B2bSlaContractPolicy(
            policy_code=code,
            account_name=acct[:100],
            monthly_retainer_inr=round(retainer, 2),
            response_sla_mins=int(payload.get('response_sla_mins', 120)),
            uptime_target_pct=round(float(payload.get('uptime_target_pct', 98.0)), 2),
            penalty_pct_per_point=round(float(payload.get('penalty_pct_per_point', 2.5)), 2),
            is_active=True,
        )
        db.session.add(pol)
        db.session.commit()
        return pol.to_dict()

    @staticmethod
    def log_breach_incident(policy_id: int, booking_id: int, delay_minutes: int, root_cause: str) -> dict:
        pol = db.session.get(B2bSlaContractPolicy, policy_id)
        if not pol:
            raise B2bSlaError("SLA contract policy not found", 404)
        inc = B2bSlaBreachTicket(
            incident_ref=f"SBI-{uuid.uuid4().hex[:10].upper()}",
            policy_id=pol.id,
            booking_id=int(booking_id),
            delay_minutes=max(1, int(delay_minutes)),
            root_cause=str(root_cause or 'Dispatch delay')[:160],
        )
        db.session.add(inc)
        db.session.commit()
        return inc.to_dict()

    @staticmethod
    def evaluate_month(policy_id: int, month_tag: str, total_tickets: int, breached_tickets: int) -> dict:
        pol = db.session.get(B2bSlaContractPolicy, policy_id)
        if not pol:
            raise B2bSlaError("SLA contract policy not found", 404)
        calc = compute_sla_scorecard_and_credit(
            total_tickets=total_tickets,
            breached_tickets=breached_tickets,
            uptime_target_pct=pol.uptime_target_pct,
            monthly_retainer_inr=pol.monthly_retainer_inr,
            penalty_pct_per_point=pol.penalty_pct_per_point,
        )
        card = B2bMonthlySlaScorecard(
            scorecard_ref=f"SSC-{uuid.uuid4().hex[:10].upper()}",
            policy_id=pol.id,
            month_tag=str(month_tag or '2026-12')[:7],
            total_tickets=max(1, int(total_tickets)),
            breached_tickets=max(0, int(breached_tickets)),
            achieved_uptime_pct=calc['achieved_uptime_pct'],
            sla_status=calc['sla_status'],
        )
        db.session.add(card)
        db.session.flush()

        credit_dict = None
        if calc['credit_amount_inr'] > 0:
            cn = B2bSlaCreditNote(
                credit_ref=f"SCN-{uuid.uuid4().hex[:10].upper()}",
                scorecard_id=card.id,
                credit_amount_inr=calc['credit_amount_inr'],
                applied_to_invoice=True,
            )
            db.session.add(cn)
            db.session.flush()
            credit_dict = cn.to_dict()

        db.session.commit()
        return {'scorecard': card.to_dict(), 'credit_note': credit_dict}
