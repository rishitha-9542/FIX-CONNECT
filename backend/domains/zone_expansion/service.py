"""
FIXCONNECT - Zone Expansion Business Service
"""

import uuid

from backend.domains.zone_expansion.models import (
    PincodeFeasibilityLead,
    WaitlistDemandSignal,
    ZoneGoLiveGate,
    ZoneLaunchBudget,
)
from backend.domains.zone_expansion.validators import (
    ZoneExpansionError,
    compute_feasibility_score,
    validate_pincode_payload,
)
from backend.extensions import db


class ZoneExpansionService:

    @staticmethod
    def get_overview() -> dict:
        leads = PincodeFeasibilityLead.query.order_by(PincodeFeasibilityLead.feasibility_score.desc()).limit(50).all()
        budgets = ZoneLaunchBudget.query.order_by(ZoneLaunchBudget.id.desc()).limit(50).all()
        return {
            'kpis': {
                'candidate_pincodes': len(leads),
                'live_zones': sum(1 for l in leads if l.launch_stage == 'LIVE'),
                'ready_to_launch': sum(1 for l in leads if l.launch_stage == 'READY_TO_LAUNCH'),
                'approved_budget_inr': round(
                    sum(float(b.marketing_budget_inr) + float(b.hub_setup_inr) for b in budgets if b.approved),
                    2,
                ),
            },
            'pincodes': [l.to_dict() for l in leads],
            'budgets': [b.to_dict() for b in budgets],
        }

    @staticmethod
    def register_pincode(payload: dict) -> dict:
        data = validate_pincode_payload(payload)
        if PincodeFeasibilityLead.query.filter_by(pincode=data['pincode']).first():
            raise ZoneExpansionError(f"Pincode {data['pincode']} already exists", 409)
        score = compute_feasibility_score(data['waitlist_signups'], data['verified_tech_supply'], data['tier_class'])
        stage = 'READY_TO_LAUNCH' if score >= 75.0 else 'SCOUTING'
        lead = PincodeFeasibilityLead(
            pincode=data['pincode'],
            city_name=data['city_name'],
            tier_class=data['tier_class'],
            waitlist_signups=data['waitlist_signups'],
            verified_tech_supply=data['verified_tech_supply'],
            feasibility_score=score,
            launch_stage=stage,
        )
        db.session.add(lead)
        db.session.commit()
        return lead.to_dict()

    @staticmethod
    def add_demand_probe(pincode_id: int, device_category: str, monthly_est_volume: int) -> dict:
        lead = db.session.get(PincodeFeasibilityLead, pincode_id)
        if not lead:
            raise ZoneExpansionError("Pincode lead not found", 404)
        probe = WaitlistDemandSignal(
            probe_ref=f"PRB-{uuid.uuid4().hex[:10].upper()}",
            pincode_id=lead.id,
            device_category=str(device_category or 'AC').upper()[:48],
            monthly_est_volume=max(1, int(monthly_est_volume)),
        )
        db.session.add(probe)
        db.session.commit()
        return probe.to_dict()

    @staticmethod
    def approve_budget(pincode_id: int, marketing_inr: float, hub_setup_inr: float, payback_months: int = 6) -> dict:
        lead = db.session.get(PincodeFeasibilityLead, pincode_id)
        if not lead:
            raise ZoneExpansionError("Pincode lead not found", 404)
        budget = ZoneLaunchBudget(
            budget_ref=f"BDG-{uuid.uuid4().hex[:10].upper()}",
            pincode_id=lead.id,
            marketing_budget_inr=round(float(marketing_inr), 2),
            hub_setup_inr=round(float(hub_setup_inr), 2),
            projected_payback_months=max(1, int(payback_months)),
            approved=True,
        )
        db.session.add(budget)
        db.session.commit()
        return budget.to_dict()

    @staticmethod
    def evaluate_go_live(pincode_id: int, spares_hub_linked: bool) -> dict:
        lead = db.session.get(PincodeFeasibilityLead, pincode_id)
        if not lead:
            raise ZoneExpansionError("Pincode lead not found", 404)
        min_techs = lead.verified_tech_supply >= 3
        passed = bool(min_techs and spares_hub_linked)
        gate = ZoneGoLiveGate(
            gate_ref=f"GLV-{uuid.uuid4().hex[:10].upper()}",
            pincode_id=lead.id,
            min_techs_met=min_techs,
            spares_hub_linked=bool(spares_hub_linked),
            passed=passed,
        )
        if passed:
            lead.launch_stage = 'LIVE'
        db.session.add(gate)
        db.session.commit()
        return {'gate': gate.to_dict(), 'pincode': lead.to_dict()}
