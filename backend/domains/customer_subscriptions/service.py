"""
FIXCONNECT - Customer Subscriptions Business Service
"""

import uuid
from datetime import date

from backend.domains.customer_subscriptions.models import (
    CustomerSubscription,
    MembershipPlan,
    SubscriptionBenefitRedemption,
    SubscriptionDunningAttempt,
)
from backend.domains.customer_subscriptions.subscription_engine import (
    calculate_benefit_discount,
    compute_cycle_dates,
    next_dunning_step,
    plan_upgrade_proration,
)
from backend.domains.customer_subscriptions.validators import (
    SubscriptionDomainError,
    validate_benefit_payload,
    validate_plan_payload,
)
from backend.extensions import db


class CustomerSubscriptionService:

    @staticmethod
    def get_overview() -> dict:
        plans = MembershipPlan.query.order_by(MembershipPlan.price_inr.asc()).all()
        subs = CustomerSubscription.query.order_by(CustomerSubscription.id.desc()).limit(50).all()
        redemptions = SubscriptionBenefitRedemption.query.order_by(SubscriptionBenefitRedemption.id.desc()).limit(50).all()
        dunning = SubscriptionDunningAttempt.query.order_by(SubscriptionDunningAttempt.id.desc()).limit(50).all()

        active_subs = [s for s in subs if s.status == 'ACTIVE']
        past_due_subs = [s for s in subs if s.status == 'PAST_DUE']
        total_savings_inr = round(sum(float(r.discount_inr) for r in redemptions), 2)
        plan_map = {p.id: p for p in plans}
        mrr_inr = 0.0
        for s in active_subs:
            p = plan_map.get(s.plan_id)
            if p:
                mrr_inr += float(p.price_inr) / 12.0 if p.billing_cycle == 'ANNUAL' else float(p.price_inr)

        return {
            'kpis': {
                'active_plans': sum(1 for p in plans if p.is_active),
                'active_subscriptions': len(active_subs),
                'past_due_subscriptions': len(past_due_subs),
                'estimated_mrr_inr': round(mrr_inr, 2),
                'member_savings_inr': total_savings_inr,
                'dunning_events': len(dunning),
            },
            'plans': [p.to_dict() for p in plans],
            'subscriptions': [s.to_dict() for s in subs],
            'redemptions': [r.to_dict() for r in redemptions],
            'dunning_attempts': [d.to_dict() for d in dunning],
        }

    @staticmethod
    def create_plan(payload: dict) -> dict:
        data = validate_plan_payload(payload)
        code = data['plan_code'] or f"FC-{data['tier'][:3]}-{uuid.uuid4().hex[:6].upper()}"
        if MembershipPlan.query.filter_by(plan_code=code).first():
            raise SubscriptionDomainError(f"Plan code '{code}' already exists", 409)
        plan = MembershipPlan(
            plan_code=code,
            plan_name=data['plan_name'],
            tier=data['tier'],
            billing_cycle=data['billing_cycle'],
            price_inr=data['price_inr'],
            free_inspections_quota=data['free_inspections_quota'],
            annual_coverage_cap_inr=data['annual_coverage_cap_inr'],
            labor_discount_pct=data['labor_discount_pct'],
            priority_sla_hours=data['priority_sla_hours'],
            is_active=data['is_active'],
        )
        db.session.add(plan)
        db.session.commit()
        return plan.to_dict()

    @staticmethod
    def enroll_customer(customer_id: int, plan_id: int, auto_renew: bool = True, start_date_iso: str | None = None) -> dict:
        if customer_id <= 0 or plan_id <= 0:
            raise SubscriptionDomainError("customer_id and plan_id must be positive integers", 400)
        plan = MembershipPlan.query.get(plan_id)
        if not plan or not plan.is_active:
            raise SubscriptionDomainError("Selected membership plan is unavailable", 404)

        existing = CustomerSubscription.query.filter_by(customer_id=customer_id, status='ACTIVE').first()
        if existing:
            raise SubscriptionDomainError("Customer already holds an ACTIVE membership subscription", 409)

        start_str, renewal_str = compute_cycle_dates(start_date_iso or date.today().isoformat(), plan.billing_cycle)
        sub = CustomerSubscription(
            subscription_ref=f"SUB-{uuid.uuid4().hex[:10].upper()}",
            customer_id=customer_id,
            plan_id=plan.id,
            status='ACTIVE',
            start_date=start_str,
            renewal_date=renewal_str,
            inspections_used=0,
            coverage_claimed_inr=0.0,
            auto_renew=bool(auto_renew),
            dunning_stage=0,
        )
        db.session.add(sub)
        db.session.commit()
        return sub.to_dict()

    @staticmethod
    def redeem_benefit(subscription_id: int, payload: dict) -> dict:
        data = validate_benefit_payload(payload)
        sub = CustomerSubscription.query.get(subscription_id)
        if not sub:
            raise SubscriptionDomainError("Subscription not found", 404)
        if sub.status != 'ACTIVE':
            raise SubscriptionDomainError(f"Cannot redeem benefits while subscription is {sub.status}", 422)
        plan = MembershipPlan.query.get(sub.plan_id)
        if not plan:
            raise SubscriptionDomainError("Backing membership plan missing", 404)

        calc = calculate_benefit_discount(
            benefit_type=data['benefit_type'],
            base_amount_inr=data['base_amount_inr'],
            inspections_used=sub.inspections_used,
            free_inspections_quota=plan.free_inspections_quota,
            coverage_claimed_inr=sub.coverage_claimed_inr,
            annual_coverage_cap_inr=plan.annual_coverage_cap_inr,
            labor_discount_pct=plan.labor_discount_pct,
        )
        if not calc['eligible']:
            raise SubscriptionDomainError(calc['reason'], 422)

        if data['benefit_type'] == 'INSPECTION_FEE_WAIVER':
            sub.inspections_used += 1
        sub.coverage_claimed_inr = round(float(sub.coverage_claimed_inr) + float(calc['discount_inr']), 2)

        redemption = SubscriptionBenefitRedemption(
            redemption_ref=f"RED-{uuid.uuid4().hex[:10].upper()}",
            subscription_id=sub.id,
            booking_id=data['booking_id'],
            benefit_type=data['benefit_type'],
            discount_inr=calc['discount_inr'],
            notes=data['notes'] or calc['reason'],
        )
        db.session.add(redemption)
        db.session.commit()
        return {
            'redemption': redemption.to_dict(),
            'calculation': calc,
            'subscription': sub.to_dict(),
        }

    @staticmethod
    def upgrade_plan(subscription_id: int, new_plan_id: int, days_remaining: int = 180) -> dict:
        sub = CustomerSubscription.query.get(subscription_id)
        if not sub:
            raise SubscriptionDomainError("Subscription not found", 404)
        if sub.status != 'ACTIVE':
            raise SubscriptionDomainError("Only ACTIVE subscriptions can switch tiers", 422)
        current_plan = MembershipPlan.query.get(sub.plan_id)
        target_plan = MembershipPlan.query.get(new_plan_id)
        if not target_plan or not target_plan.is_active:
            raise SubscriptionDomainError("Target membership plan is unavailable", 404)
        if target_plan.id == current_plan.id:
            raise SubscriptionDomainError("Subscription is already on this plan", 422)

        cycle_days = 365 if current_plan.billing_cycle == 'ANNUAL' else 30
        proration = plan_upgrade_proration(
            current_price_inr=current_plan.price_inr,
            new_price_inr=target_plan.price_inr,
            days_remaining=days_remaining,
            total_cycle_days=cycle_days,
        )
        sub.plan_id = target_plan.id
        db.session.commit()
        return {
            'subscription': sub.to_dict(),
            'new_plan': target_plan.to_dict(),
            'proration': proration,
        }

    @staticmethod
    def trigger_renewal_dunning(subscription_id: int) -> dict:
        sub = CustomerSubscription.query.get(subscription_id)
        if not sub:
            raise SubscriptionDomainError("Subscription not found", 404)
        plan = MembershipPlan.query.get(sub.plan_id)
        step = next_dunning_step(sub.dunning_stage)
        if step['exhausted']:
            sub.status = 'EXPIRED'
            attempt = SubscriptionDunningAttempt(
                attempt_ref=f"DUN-{uuid.uuid4().hex[:10].upper()}",
                subscription_id=sub.id,
                attempt_number=step['attempt_number'],
                channel=step['channel'],
                status='EXHAUSTED',
                amount_due_inr=float(plan.price_inr),
                grace_until=step['grace_until'],
            )
        else:
            sub.status = 'PAST_DUE'
            sub.dunning_stage = step['attempt_number']
            attempt = SubscriptionDunningAttempt(
                attempt_ref=f"DUN-{uuid.uuid4().hex[:10].upper()}",
                subscription_id=sub.id,
                attempt_number=step['attempt_number'],
                channel=step['channel'],
                status='SENT',
                amount_due_inr=float(plan.price_inr),
                grace_until=step['grace_until'],
            )
        db.session.add(attempt)
        db.session.commit()
        return {'subscription': sub.to_dict(), 'dunning_attempt': attempt.to_dict()}

    @staticmethod
    def recover_payment(subscription_id: int) -> dict:
        sub = CustomerSubscription.query.get(subscription_id)
        if not sub:
            raise SubscriptionDomainError("Subscription not found", 404)
        plan = MembershipPlan.query.get(sub.plan_id)
        _, next_renewal = compute_cycle_dates(date.today().isoformat(), plan.billing_cycle)
        sub.status = 'ACTIVE'
        sub.dunning_stage = 0
        sub.inspections_used = 0
        sub.coverage_claimed_inr = 0.0
        sub.renewal_date = next_renewal
        last_attempt = (
            SubscriptionDunningAttempt.query.filter_by(subscription_id=sub.id)
            .order_by(SubscriptionDunningAttempt.id.desc())
            .first()
        )
        if last_attempt and last_attempt.status == 'SENT':
            last_attempt.status = 'RECOVERED'
        db.session.commit()
        return sub.to_dict()

    @staticmethod
    def cancel_subscription(subscription_id: int) -> dict:
        sub = CustomerSubscription.query.get(subscription_id)
        if not sub:
            raise SubscriptionDomainError("Subscription not found", 404)
        sub.auto_renew = False
        sub.status = 'CANCELLED'
        db.session.commit()
        return sub.to_dict()
