"""
FIXCONNECT - Dynamic Pricing Rules Service
"""

import uuid

from backend.domains.dynamic_pricing_rules.models import (
    DynamicPricingRule,
    PricingQuoteSimulation,
    PricingRebateVoucher,
    PricingSurgeOverride,
)
from backend.domains.dynamic_pricing_rules.pricing_engine import evaluate_quote_breakdown
from backend.domains.dynamic_pricing_rules.validators import (
    PricingRuleError,
    validate_rule_payload,
    validate_voucher_payload,
)
from backend.extensions import db


class DynamicPricingService:

    @staticmethod
    def get_overview() -> dict:
        rules = DynamicPricingRule.query.order_by(DynamicPricingRule.priority_order.asc()).all()
        vouchers = PricingRebateVoucher.query.order_by(PricingRebateVoucher.id.desc()).all()
        overrides = PricingSurgeOverride.query.order_by(PricingSurgeOverride.id.desc()).all()
        quotes = PricingQuoteSimulation.query.order_by(PricingQuoteSimulation.id.desc()).limit(50).all()

        avg_mult = round(
            sum(float(q.applied_multiplier) for q in quotes) / len(quotes),
            3,
        ) if quotes else 1.0
        total_rebates = round(sum(float(q.rebate_inr) for q in quotes), 2)

        return {
            'kpis': {
                'active_rules': sum(1 for r in rules if r.is_active),
                'active_vouchers': sum(1 for v in vouchers if v.is_active),
                'active_surge_overrides': sum(1 for o in overrides if o.is_active),
                'quotes_simulated': len(quotes),
                'avg_applied_multiplier': avg_mult,
                'total_rebates_granted_inr': total_rebates,
            },
            'rules': [r.to_dict() for r in rules],
            'vouchers': [v.to_dict() for v in vouchers],
            'overrides': [o.to_dict() for o in overrides],
            'quotes': [q.to_dict() for q in quotes],
        }

    @staticmethod
    def create_rule(payload: dict) -> dict:
        data = validate_rule_payload(payload)
        code = data['rule_code'] or f"DPR-{data['zone_code'][:4]}-{uuid.uuid4().hex[:5].upper()}"
        if DynamicPricingRule.query.filter_by(rule_code=code).first():
            raise PricingRuleError(f"Rule code '{code}' already exists", 409)
        rule = DynamicPricingRule(
            rule_code=code,
            zone_code=data['zone_code'],
            device_category=data['device_category'],
            season_tag=data['season_tag'],
            time_band=data['time_band'],
            multiplier=data['multiplier'],
            flat_rebate_inr=data['flat_rebate_inr'],
            max_inspection_fee_inr=data['max_inspection_fee_inr'],
            priority_order=data['priority_order'],
            is_active=data['is_active'],
        )
        db.session.add(rule)
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def create_voucher(payload: dict) -> dict:
        data = validate_voucher_payload(payload)
        if PricingRebateVoucher.query.filter_by(voucher_code=data['voucher_code']).first():
            raise PricingRuleError(f"Voucher '{data['voucher_code']}' already exists", 409)
        voucher = PricingRebateVoucher(**data)
        db.session.add(voucher)
        db.session.commit()
        return voucher.to_dict()

    @staticmethod
    def set_surge_override(zone_code: str, capped_multiplier: float, reason: str, admin_id: int) -> dict:
        zone = str(zone_code or '').upper().strip()
        if not zone:
            raise PricingRuleError("zone_code is required", 400)
        if not (0.8 <= float(capped_multiplier) <= 1.5):
            raise PricingRuleError("capped_multiplier must be between 0.8 and 1.5", 422)
        if len(str(reason or '').strip()) < 4:
            raise PricingRuleError("reason must describe operational trigger", 400)
        override = PricingSurgeOverride(
            override_ref=f"OVR-{uuid.uuid4().hex[:8].upper()}",
            zone_code=zone,
            capped_multiplier=round(float(capped_multiplier), 3),
            reason=str(reason).strip()[:200],
            approved_by_admin_id=int(admin_id),
            is_active=True,
        )
        db.session.add(override)
        db.session.commit()
        return override.to_dict()

    @staticmethod
    def simulate_quote(payload: dict) -> dict:
        zone = str(payload.get('zone_code', 'DEFAULT')).upper().strip()
        device = str(payload.get('device_category', 'ALL')).upper().strip()
        season = str(payload.get('season_tag', 'STANDARD')).upper().strip()
        band = str(payload.get('time_band', 'STANDARD')).upper().strip()
        try:
            base_labor = float(payload.get('base_labor_inr', 0.0))
            requested_insp = float(payload.get('inspection_fee_inr', 199.0))
        except (TypeError, ValueError) as exc:
            raise PricingRuleError("base_labor_inr and inspection_fee_inr must be numeric", 400) from exc
        if base_labor <= 0:
            raise PricingRuleError("base_labor_inr must be positive", 400)

        matched_rule = (
            DynamicPricingRule.query.filter_by(
                zone_code=zone,
                device_category=device,
                season_tag=season,
                time_band=band,
                is_active=True,
            )
            .order_by(DynamicPricingRule.priority_order.asc())
            .first()
        )
        if not matched_rule:
            matched_rule = (
                DynamicPricingRule.query.filter_by(zone_code=zone, is_active=True)
                .order_by(DynamicPricingRule.priority_order.asc())
                .first()
            )

        override = (
            PricingSurgeOverride.query.filter_by(zone_code=zone, is_active=True)
            .order_by(PricingSurgeOverride.id.desc())
            .first()
        )

        voucher_code = str(payload.get('voucher_code', '')).upper().strip()
        voucher = PricingRebateVoucher.query.filter_by(voucher_code=voucher_code, is_active=True).first() if voucher_code else None

        breakdown = evaluate_quote_breakdown(
            base_labor_inr=base_labor,
            requested_inspection_inr=requested_insp,
            rule_multiplier=matched_rule.multiplier if matched_rule else 1.0,
            rule_flat_rebate_inr=matched_rule.flat_rebate_inr if matched_rule else 0.0,
            rule_max_inspection_inr=matched_rule.max_inspection_fee_inr if matched_rule else 199.0,
            surge_override_cap=override.capped_multiplier if override else None,
            voucher_discount_pct=voucher.discount_pct if voucher else 0.0,
            voucher_max_discount_inr=voucher.max_discount_inr if voucher else 0.0,
            voucher_min_labor_inr=voucher.min_labor_inr if voucher else 0.0,
        )

        sim = PricingQuoteSimulation(
            quote_ref=f"QSIM-{uuid.uuid4().hex[:10].upper()}",
            zone_code=zone,
            device_category=device,
            base_labor_inr=round(base_labor, 2),
            booking_fee_inr=breakdown['booking_fee_inr'],
            inspection_fee_inr=breakdown['inspection_fee_inr'],
            applied_multiplier=breakdown['applied_multiplier'],
            rebate_inr=breakdown['rebate_inr'],
            final_estimate_inr=breakdown['final_estimate_inr'],
            rule_id=matched_rule.id if matched_rule else None,
        )
        db.session.add(sim)
        db.session.commit()
        return {'simulation': sim.to_dict(), 'breakdown': breakdown}
