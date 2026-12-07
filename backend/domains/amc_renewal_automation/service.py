"""
FIXCONNECT - AMC Renewal Automation Business Service
"""

import uuid

from backend.domains.amc_renewal_automation.models import (
    AmcExpirationCandidate,
    AmcRenewalConversionLog,
    AmcRenewalQuote,
    AmcRenewalRule,
)
from backend.domains.amc_renewal_automation.validators import (
    AmcRenewalError,
    calculate_renewal_quote,
)
from backend.extensions import db


class AmcRenewalAutomationService:

    @staticmethod
    def get_overview() -> dict:
        rules = AmcRenewalRule.query.order_by(AmcRenewalRule.id.desc()).all()
        cands = AmcExpirationCandidate.query.order_by(AmcExpirationCandidate.days_to_expiry.asc()).limit(50).all()
        quotes = AmcRenewalQuote.query.order_by(AmcRenewalQuote.id.desc()).limit(50).all()
        convs = AmcRenewalConversionLog.query.order_by(AmcRenewalConversionLog.id.desc()).limit(50).all()
        return {
            'kpis': {
                'active_rules': sum(1 for r in rules if r.is_active),
                'expiring_candidates': sum(1 for c in cands if c.status != 'RENEWED'),
                'quotes_sent': len(quotes),
                'converted_revenue_inr': round(sum(float(c.collected_inr) for c in convs), 2),
            },
            'rules': [r.to_dict() for r in rules],
            'candidates': [c.to_dict() for c in cands],
            'quotes': [q.to_dict() for q in quotes],
        }

    @staticmethod
    def create_rule(payload: dict) -> dict:
        code = str(payload.get('rule_code', '')).upper().strip() or f"AMC-{uuid.uuid4().hex[:6].upper()}"
        if AmcRenewalRule.query.filter_by(rule_code=code).first():
            raise AmcRenewalError(f"Rule '{code}' already exists", 409)
        rule = AmcRenewalRule(
            rule_code=code,
            min_appliances=max(1, int(payload.get('min_appliances', 2))),
            early_bird_days=max(1, int(payload.get('early_bird_days', 15))),
            loyalty_discount_pct=round(float(payload.get('loyalty_discount_pct', 10.0)), 2),
            multi_unit_bonus_pct=round(float(payload.get('multi_unit_bonus_pct', 5.0)), 2),
            is_active=True,
        )
        db.session.add(rule)
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def register_candidate(customer_id: int, contract_ref: str, appliance_count: int, days_to_expiry: int, base_renewal_inr: float) -> dict:
        if customer_id <= 0 or float(base_renewal_inr) <= 0:
            raise AmcRenewalError("Positive customer_id and base_renewal_inr required", 400)
        cand = AmcExpirationCandidate(
            candidate_ref=f"EXP-{uuid.uuid4().hex[:10].upper()}",
            customer_id=customer_id,
            contract_ref=str(contract_ref or 'AMC-BASE')[:48],
            appliance_count=max(1, int(appliance_count)),
            days_to_expiry=int(days_to_expiry),
            base_renewal_inr=round(float(base_renewal_inr), 2),
            status='PENDING_QUOTE',
        )
        db.session.add(cand)
        db.session.commit()
        return cand.to_dict()

    @staticmethod
    def generate_quote(candidate_id: int, rule_id: int | None = None) -> dict:
        cand = db.session.get(AmcExpirationCandidate, candidate_id)
        if not cand:
            raise AmcRenewalError("Expiration candidate not found", 404)
        rule = db.session.get(AmcRenewalRule, rule_id) if rule_id else AmcRenewalRule.query.filter_by(is_active=True).order_by(AmcRenewalRule.id.desc()).first()
        calc = calculate_renewal_quote(
            base_renewal_inr=cand.base_renewal_inr,
            appliance_count=cand.appliance_count,
            days_to_expiry=cand.days_to_expiry,
            min_appliances=rule.min_appliances if rule else 2,
            early_bird_days=rule.early_bird_days if rule else 15,
            loyalty_discount_pct=rule.loyalty_discount_pct if rule else 10.0,
            multi_unit_bonus_pct=rule.multi_unit_bonus_pct if rule else 5.0,
        )
        quote = AmcRenewalQuote(
            quote_ref=f"AMCQ-{uuid.uuid4().hex[:8].upper()}",
            candidate_id=cand.id,
            discount_pct=calc['discount_pct'],
            quoted_total_inr=calc['quoted_total_inr'],
            status='SENT',
        )
        cand.status = 'QUOTED'
        db.session.add(quote)
        db.session.commit()
        return quote.to_dict()

    @staticmethod
    def accept_quote(quote_id: int, payment_ref: str) -> dict:
        quote = db.session.get(AmcRenewalQuote, quote_id)
        if not quote:
            raise AmcRenewalError("Renewal quote not found", 404)
        if quote.status == 'ACCEPTED':
            raise AmcRenewalError("Quote already accepted", 422)
        cand = db.session.get(AmcExpirationCandidate, quote.candidate_id)
        quote.status = 'ACCEPTED'
        if cand:
            cand.status = 'RENEWED'
        conv = AmcRenewalConversionLog(
            conv_ref=f"CNV-{uuid.uuid4().hex[:10].upper()}",
            quote_id=quote.id,
            payment_ref=str(payment_ref or 'UPI-AUTO')[:48],
            collected_inr=quote.quoted_total_inr,
        )
        db.session.add(conv)
        db.session.commit()
        return {'quote': quote.to_dict(), 'conversion': conv.to_dict()}
