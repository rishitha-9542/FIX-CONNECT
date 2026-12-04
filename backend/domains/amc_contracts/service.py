"""
FIXCONNECT - AMC Contracts Service Layer
Orchestrates plan management, quote computation, subscription purchase, visit scheduling,
consumption, rescheduling, renewals, prorated cancellations, and Ind AS 115 revenue analytics.
"""

from datetime import datetime, timezone
from decimal import Decimal
import uuid

from backend.extensions import db
from backend.models import User
from backend.domains.amc_contracts.models import (
    AMCPlan,
    AMCRenewalEvent,
    AMCSubscription,
    AMCVisitSchedule,
)
from backend.domains.amc_contracts.pricing_proration import (
    calculate_prorated_cancellation_refund,
    calculate_quote,
    serialize_pricing_dict,
)
from backend.domains.amc_contracts.renewal_engine import (
    add_months,
    generate_revenue_schedule_and_forecast,
    process_renewal,
    sweep_expired_contracts,
)
from backend.domains.amc_contracts.schedule_generator import (
    evaluate_sla_breach_credit,
    generate_visit_schedule,
    reschedule_visit,
)
from backend.domains.amc_contracts.validators import (
    AMCEntitlementError,
    AMCNotFoundError,
    AMCStateError,
    AMCValidationError,
    parse_iso_date,
    today_utc,
    validate_cancellation_eligibility,
    validate_plan_payload,
    validate_subscription_payload,
    validate_visit_consumption,
)


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _resolve_customer_id_or_raise(user: User) -> int:
    profile = getattr(user, 'customer_profile', None)
    if profile is not None:
        return profile.id
    raise AMCEntitlementError("Customer profile is required for AMC subscriptions.")


def _get_sub_with_authz(sub_id: int, current_user: User) -> AMCSubscription:
    sub = db.session.get(AMCSubscription, sub_id)
    if not sub:
        raise AMCNotFoundError(f"AMC subscription {sub_id} not found.")
    if current_user.role != 'ADMIN':
        cust_id = _resolve_customer_id_or_raise(current_user)
        if sub.customer_id != cust_id:
            raise AMCEntitlementError("You are not authorized to access another customer's AMC subscription.")
    return sub


class AMCContractsService:
    """Service layer for FixConnect AMC Plans & Subscriptions."""

    @staticmethod
    def list_plans(active_only: bool = True, device_category: str | None = None, tier: str | None = None) -> list[dict]:
        query = AMCPlan.query
        if active_only:
            query = query.filter_by(is_active=True)
        if device_category:
            query = query.filter(AMCPlan.device_category.ilike(f"%{device_category.strip()}%"))
        if tier:
            query = query.filter_by(tier=tier.strip().upper())
        plans = query.order_by(AMCPlan.id.asc()).all()
        return [p.to_dict() for p in plans]

    @staticmethod
    def create_plan(payload: dict) -> dict:
        clean = validate_plan_payload(payload, partial=False)
        if AMCPlan.query.filter_by(plan_code=clean['plan_code']).first():
            raise AMCStateError(f"AMC plan code '{clean['plan_code']}' already exists.")
        plan = AMCPlan(**clean)
        db.session.add(plan)
        db.session.commit()
        return plan.to_dict()

    @staticmethod
    def update_plan(plan_id: int, payload: dict) -> dict:
        plan = db.session.get(AMCPlan, plan_id)
        if not plan:
            raise AMCNotFoundError(f"AMC plan {plan_id} not found.")
        clean = validate_plan_payload(payload, partial=True, existing_plan=plan)
        for key, val in clean.items():
            setattr(plan, key, val)
        db.session.commit()
        return plan.to_dict()

    @staticmethod
    def quote_plan(plan_id: int, payload: dict) -> dict:
        plan = db.session.get(AMCPlan, plan_id)
        if not plan or not plan.is_active:
            raise AMCNotFoundError(f"Active AMC plan {plan_id} not found.")
        try:
            unit_count = int((payload or {}).get('unit_count', 1))
        except (TypeError, ValueError) as exc:
            raise AMCValidationError("unit_count must be an integer.") from exc
        promo = Decimal(str((payload or {}).get('promo_discount_pct', 0)))
        loyalty = Decimal(str((payload or {}).get('loyalty_discount_pct', 0)))
        quote = calculate_quote(
            base_price=plan.base_price,
            gst_rate_pct=plan.gst_rate_pct,
            unit_count=unit_count,
            promo_discount_pct=promo,
            loyalty_discount_pct=loyalty,
        )
        return {
            'plan': plan.to_dict(),
            'quote': serialize_pricing_dict(quote),
        }

    @staticmethod
    def create_subscription(customer_user: User, payload: dict) -> dict:
        customer_id = _resolve_customer_id_or_raise(customer_user)
        clean = validate_subscription_payload(payload)

        plan = db.session.get(AMCPlan, clean['plan_id'])
        if not plan or not plan.is_active:
            raise AMCNotFoundError(f"Active AMC plan {clean['plan_id']} not found.")

        quote = calculate_quote(
            base_price=plan.base_price,
            gst_rate_pct=plan.gst_rate_pct,
            unit_count=clean['unit_count'],
            promo_discount_pct=clean['promo_discount_pct'],
        )
        start_date = clean['start_date']
        end_date = add_months(start_date, plan.duration_months)
        total_visits = plan.included_visits * clean['unit_count']
        contract_num = f"AMC-{start_date.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        sub = AMCSubscription(
            contract_number=contract_num,
            customer_id=customer_id,
            plan_id=plan.id,
            appliance_label=clean['appliance_label'],
            appliance_serial=clean['appliance_serial'],
            service_address=clean['service_address'],
            pincode=clean['pincode'],
            start_date=start_date,
            end_date=end_date,
            status='ACTIVE',
            auto_renew=clean['auto_renew'],
            visits_total=total_visits,
            visits_remaining=total_visits,
            total_paid=quote['total_payable'],
            gst_paid=quote['gst_amount'],
        )
        db.session.add(sub)
        db.session.flush()

        visits_spec = generate_visit_schedule(
            start_date=start_date,
            end_date=end_date,
            visit_frequency=plan.visit_frequency,
            included_visits=total_visits,
        )
        for spec in visits_spec:
            db.session.add(AMCVisitSchedule(subscription_id=sub.id, **spec))

        db.session.add(
            AMCRenewalEvent(
                subscription_id=sub.id,
                event_type='ACTIVATED',
                previous_end_date=None,
                new_end_date=end_date,
                amount_delta=quote['total_payable'],
                notes=f"Subscription activated on plan {plan.plan_code} ({clean['unit_count']} unit(s)).",
                actor_user_id=customer_user.id,
            )
        )
        db.session.commit()
        return {
            'subscription': sub.to_dict(include_visits=True, include_events=True),
            'quote': serialize_pricing_dict(quote),
        }

    @staticmethod
    def list_my_subscriptions(customer_user: User) -> list[dict]:
        customer_id = _resolve_customer_id_or_raise(customer_user)
        subs = AMCSubscription.query.filter_by(customer_id=customer_id).order_by(AMCSubscription.id.desc()).all()
        return [s.to_dict(include_visits=True) for s in subs]

    @staticmethod
    def list_all_subscriptions(status: str | None = None) -> list[dict]:
        query = AMCSubscription.query
        if status:
            query = query.filter_by(status=status.strip().upper())
        subs = query.order_by(AMCSubscription.id.desc()).all()
        return [s.to_dict(include_visits=True) for s in subs]

    @staticmethod
    def get_subscription_detail(sub_id: int, current_user: User) -> dict:
        sub = _get_sub_with_authz(sub_id, current_user)
        return sub.to_dict(include_visits=True, include_events=True)

    @staticmethod
    def reschedule_subscription_visit(sub_id: int, visit_id: int, current_user: User, new_date_raw) -> dict:
        sub = _get_sub_with_authz(sub_id, current_user)
        visit = AMCVisitSchedule.query.filter_by(id=visit_id, subscription_id=sub.id).first()
        if not visit:
            raise AMCNotFoundError(f"Visit {visit_id} not found on subscription {sub_id}.")
        new_date = parse_iso_date(new_date_raw, 'scheduled_date')
        siblings = sub.visits.all()
        reschedule_visit(visit, new_date, sub, sibling_visits=siblings)
        db.session.commit()
        return visit.to_dict()

    @staticmethod
    def consume_subscription_visit(sub_id: int, visit_id: int, current_user: User, booking_id: str | None = None) -> dict:
        sub = _get_sub_with_authz(sub_id, current_user)
        visit = AMCVisitSchedule.query.filter_by(id=visit_id, subscription_id=sub.id).first()
        if not visit:
            raise AMCNotFoundError(f"Visit {visit_id} not found on subscription {sub_id}.")
        validate_visit_consumption(visit, sub)
        visit.status = 'BOOKED'
        visit.linked_booking_id = booking_id or f"AMC-BK-{visit.id}"
        sub.visits_remaining = max(0, int(sub.visits_remaining) - 1)
        db.session.commit()
        return {
            'visit': visit.to_dict(),
            'visits_remaining': sub.visits_remaining,
        }

    @staticmethod
    def complete_subscription_visit(
        sub_id: int,
        visit_id: int,
        admin_user: User,
        technician_id: int | None = None,
        notes: str | None = None,
        dispatch_delay_hours: int = 0,
    ) -> dict:
        sub = db.session.get(AMCSubscription, sub_id)
        if not sub:
            raise AMCNotFoundError(f"AMC subscription {sub_id} not found.")
        visit = AMCVisitSchedule.query.filter_by(id=visit_id, subscription_id=sub.id).first()
        if not visit:
            raise AMCNotFoundError(f"Visit {visit_id} not found on subscription {sub_id}.")
        if visit.status == 'COMPLETED':
            raise AMCStateError(f"Visit #{visit.visit_sequence} is already COMPLETED.")
        if visit.status == 'CANCELLED':
            raise AMCStateError(f"Cancelled visit #{visit.visit_sequence} cannot be completed.")

        if visit.status == 'UPCOMING':
            sub.visits_remaining = max(0, int(sub.visits_remaining or 0) - 1)

        visit.status = 'COMPLETED'
        visit.assigned_technician_id = technician_id
        visit.inspection_notes = (notes or '').strip() or 'Preventive maintenance inspection completed.'
        visit.completed_at = _utcnow_naive()

        credit_eval = evaluate_sla_breach_credit(sub, visit, dispatch_delay_hours)
        if credit_eval['eligible']:
            db.session.add(
                AMCRenewalEvent(
                    subscription_id=sub.id,
                    event_type='SLA_CREDIT_ISSUED',
                    previous_end_date=sub.end_date,
                    new_end_date=sub.end_date,
                    amount_delta=credit_eval['credit_amount'],
                    notes=f"SLA delay ({dispatch_delay_hours}h vs {credit_eval['sla_hours']}h) credit issued.",
                    actor_user_id=admin_user.id,
                )
            )
        db.session.commit()
        return {
            'visit': visit.to_dict(),
            'sla_credit': {
                'eligible': credit_eval['eligible'],
                'credit_amount': float(credit_eval['credit_amount']),
                'breach_hours': credit_eval['breach_hours'],
            },
        }

    @staticmethod
    def renew_subscription(sub_id: int, current_user: User, payload: dict | None = None) -> dict:
        sub = _get_sub_with_authz(sub_id, current_user)
        target_plan = None
        if payload and payload.get('plan_id'):
            target_plan = db.session.get(AMCPlan, int(payload['plan_id']))
            if not target_plan:
                raise AMCNotFoundError(f"Target AMC plan {payload['plan_id']} not found.")
        promo = Decimal(str((payload or {}).get('promo_discount_pct', 0)))
        result = process_renewal(
            subscription=sub,
            target_plan=target_plan,
            actor_user_id=current_user.id,
            promo_discount_pct=promo,
        )
        db.session.commit()
        return {
            'subscription': result['subscription'].to_dict(include_visits=True, include_events=True),
            'zero_lapse_loyalty_applied': result['zero_lapse_loyalty_applied'],
            'quote': result['quote'],
            'added_visits_count': result['added_visits_count'],
        }

    @staticmethod
    def cancel_subscription(sub_id: int, current_user: User, reason: str | None = None) -> dict:
        sub = _get_sub_with_authz(sub_id, current_user)
        validate_cancellation_eligibility(sub)
        refund_info = calculate_prorated_cancellation_refund(sub)

        sub.status = 'CANCELLED'
        sub.cancelled_at = _utcnow_naive()
        sub.refund_amount = refund_info['total_refund']
        sub.cancellation_reason = (reason or '').strip() or 'Customer requested mid-term cancellation.'

        for visit in sub.visits.all():
            if visit.status in ('UPCOMING', 'BOOKED'):
                visit.status = 'CANCELLED'

        db.session.add(
            AMCRenewalEvent(
                subscription_id=sub.id,
                event_type='CANCELLED',
                previous_end_date=sub.end_date,
                new_end_date=today_utc(),
                amount_delta=-refund_info['total_refund'],
                notes=f"Cancelled with prorated refund Rs {refund_info['total_refund']}.",
                actor_user_id=current_user.id,
            )
        )
        db.session.commit()
        return {
            'subscription': sub.to_dict(include_visits=True, include_events=True),
            'refund_breakdown': serialize_pricing_dict(refund_info),
        }

    @staticmethod
    def sweep_expirations(admin_user: User, as_of_date_raw: str | None = None) -> dict:
        ref_date = parse_iso_date(as_of_date_raw, 'as_of_date') if as_of_date_raw else today_utc()
        summary = sweep_expired_contracts(as_of_date=ref_date, actor_user_id=admin_user.id)
        db.session.commit()
        return summary

    @staticmethod
    def analytics_revenue_schedule() -> dict:
        return generate_revenue_schedule_and_forecast()
