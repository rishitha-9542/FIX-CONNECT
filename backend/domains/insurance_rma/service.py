"""
FIXCONNECT - Insurance Protection Plans & OEM RMA Domain Service
"""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import uuid
from typing import Any, Dict, List, Optional

from backend.extensions import db
from backend.domains.insurance_rma.adjudication_engine import (
    TIER_CONFIG,
    can_transition_claim,
    can_transition_rma,
    compute_policy_quote,
    score_claim_and_payout,
)
from backend.domains.insurance_rma.models import (
    InsuranceClaim,
    ProtectionPolicy,
    RMAReturnOrder,
    VendorRMACreditNote,
)
from backend.domains.insurance_rma.validators import (
    InsuranceRMAError,
    validate_claim_adjudication_payload,
    validate_claim_payload,
    validate_policy_payload,
    validate_rma_payload,
    validate_rma_transition,
    validate_vendor_credit_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class InsuranceRMAService:
    """Transactional service layer for appliance protection underwriting, claims & OEM RMAs."""

    @staticmethod
    def preview_quote(payload: Dict[str, Any]) -> Dict[str, Any]:
        clean = validate_policy_payload(payload)
        quote = compute_policy_quote(
            appliance_category=clean['appliance_category'],
            invoice_value=clean['invoice_value'],
            purchase_date=clean['purchase_date'],
            start_date=clean['start_date'],
            coverage_tier=clean['coverage_tier'],
            term_years=clean['term_years'],
        )
        return {
            'appliance_category': clean['appliance_category'],
            'coverage_tier': clean['coverage_tier'],
            'invoice_value': float(clean['invoice_value']),
            'term_years': clean['term_years'],
            'annual_premium': float(quote['annual_premium']),
            'total_premium': float(quote['total_premium']),
            'coverage_limit': float(quote['coverage_limit']),
            'deductible_pct': float(quote['deductible_pct']),
            'waiting_period_days': quote['waiting_period_days'],
            'covers_adp': quote['covers_adp'],
            'start_date': clean['start_date'].isoformat(),
            'end_date': quote['end_date'].isoformat(),
        }

    @staticmethod
    def create_policy(
        payload: Dict[str, Any],
        *,
        customer_id: int,
        underwritten_by_user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        clean = validate_policy_payload(payload)
        existing_active = ProtectionPolicy.query.filter_by(
            serial_number=clean['serial_number'],
            status='ACTIVE',
        ).first()
        if existing_active:
            raise InsuranceRMAError(
                f"Active protection policy already exists for serial {clean['serial_number']}",
                status_code=409,
            )

        quote = compute_policy_quote(
            appliance_category=clean['appliance_category'],
            invoice_value=clean['invoice_value'],
            purchase_date=clean['purchase_date'],
            start_date=clean['start_date'],
            coverage_tier=clean['coverage_tier'],
            term_years=clean['term_years'],
        )

        policy = ProtectionPolicy(
            policy_number=_gen_ref('POL'),
            customer_id=customer_id,
            appliance_id=clean['appliance_id'],
            appliance_category=clean['appliance_category'],
            brand_name=clean['brand_name'],
            model_number=clean['model_number'],
            serial_number=clean['serial_number'],
            invoice_value=clean['invoice_value'],
            purchase_date=clean['purchase_date'],
            coverage_tier=clean['coverage_tier'],
            annual_premium=quote['annual_premium'],
            coverage_limit=quote['coverage_limit'],
            utilized_coverage=Decimal('0.00'),
            deductible_pct=quote['deductible_pct'],
            waiting_period_days=quote['waiting_period_days'],
            start_date=clean['start_date'],
            end_date=quote['end_date'],
            status='ACTIVE',
            underwritten_by_user_id=underwritten_by_user_id,
        )
        db.session.add(policy)
        db.session.commit()
        return policy.to_dict()

    @staticmethod
    def list_policies(
        *,
        customer_id: Optional[int] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = ProtectionPolicy.query
        if customer_id is not None:
            query = query.filter_by(customer_id=customer_id)
        if status:
            query = query.filter_by(status=status.upper())
        rows = query.order_by(ProtectionPolicy.created_at.desc(), ProtectionPolicy.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_policy(policy_id: int, *, actor_user_id: int, actor_role: str) -> Dict[str, Any]:
        policy = db.session.get(ProtectionPolicy, policy_id)
        if not policy:
            raise InsuranceRMAError("Protection policy not found", status_code=404)
        if actor_role != 'admin' and policy.customer_id != actor_user_id:
            raise InsuranceRMAError("Forbidden: policy belongs to another customer", status_code=403)
        data = policy.to_dict()
        data['claims'] = [c.to_dict() for c in policy.claims]
        return data

    @staticmethod
    def cancel_policy(policy_id: int, *, actor_user_id: int, actor_role: str) -> Dict[str, Any]:
        policy = db.session.get(ProtectionPolicy, policy_id)
        if not policy:
            raise InsuranceRMAError("Protection policy not found", status_code=404)
        if actor_role != 'admin' and policy.customer_id != actor_user_id:
            raise InsuranceRMAError("Forbidden: cannot cancel another customer's policy", status_code=403)
        if policy.status != 'ACTIVE':
            raise InsuranceRMAError(f"Only ACTIVE policies can be cancelled (current: {policy.status})")
        policy.status = 'CANCELLED'
        db.session.commit()
        return policy.to_dict()

    @staticmethod
    def submit_claim(
        payload: Dict[str, Any],
        *,
        actor_user_id: int,
        actor_role: str,
    ) -> Dict[str, Any]:
        clean = validate_claim_payload(payload)
        policy = db.session.get(ProtectionPolicy, clean['policy_id'])
        if not policy:
            raise InsuranceRMAError("Referenced protection policy not found", status_code=404)
        if actor_role != 'admin' and policy.customer_id != actor_user_id:
            raise InsuranceRMAError("Forbidden: cannot file claim on another customer's policy", status_code=403)
        if policy.status != 'ACTIVE':
            raise InsuranceRMAError(f"Cannot file claim against {policy.status} policy")

        incident = clean['incident_date']
        if incident > date.today():
            raise InsuranceRMAError("incident_date cannot be in the future")
        if incident < policy.start_date or incident > policy.end_date:
            raise InsuranceRMAError("incident_date falls outside policy coverage period")

        waiting_end = policy.start_date + timedelta(days=policy.waiting_period_days)
        if incident < waiting_end:
            raise InsuranceRMAError(
                f"Claim ineligible during {policy.waiting_period_days}-day waiting period (ends {waiting_end.isoformat()})"
            )

        tier_cfg = TIER_CONFIG[policy.coverage_tier]
        if clean['claim_type'] == 'ACCIDENTAL_DAMAGE' and not tier_cfg['covers_adp']:
            raise InsuranceRMAError(
                f"Coverage tier {policy.coverage_tier} does not cover ACCIDENTAL_DAMAGE"
            )

        remaining_cov = max(
            Decimal('0.00'),
            Decimal(str(policy.coverage_limit)) - Decimal(str(policy.utilized_coverage or 0)),
        )
        if remaining_cov <= Decimal('0.00'):
            raise InsuranceRMAError("Policy coverage limit has been exhausted")

        prior_claims = InsuranceClaim.query.filter_by(policy_id=policy.id).all()
        prior_rejected = sum(1 for c in prior_claims if c.status == 'REJECTED')

        scored = score_claim_and_payout(
            policy_start_date=policy.start_date,
            purchase_date=policy.purchase_date,
            waiting_period_days=policy.waiting_period_days,
            coverage_tier=policy.coverage_tier,
            deductible_pct=Decimal(str(policy.deductible_pct)),
            remaining_coverage=remaining_cov,
            incident_date=incident,
            claimed_amount=clean['claimed_amount'],
            prior_claims_count=len(prior_claims),
            prior_rejected_count=prior_rejected,
        )

        claim = InsuranceClaim(
            claim_number=_gen_ref('CLM'),
            policy_id=policy.id,
            customer_id=policy.customer_id,
            booking_id=clean['booking_id'],
            claim_type=clean['claim_type'],
            incident_date=incident,
            description=clean['description'],
            claimed_amount=clean['claimed_amount'],
            depreciation_deducted=scored['depreciation_deducted'],
            deductible_amount=scored['deductible_amount'],
            approved_payout=scored['approved_payout'],
            fraud_risk_score=scored['fraud_risk_score'],
            status=scored['initial_status'],
        )
        db.session.add(claim)
        db.session.commit()
        return claim.to_dict()

    @staticmethod
    def list_claims(
        *,
        customer_id: Optional[int] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = InsuranceClaim.query
        if customer_id is not None:
            query = query.filter_by(customer_id=customer_id)
        if status:
            query = query.filter_by(status=status.upper())
        rows = query.order_by(InsuranceClaim.created_at.desc(), InsuranceClaim.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def adjudicate_claim(
        claim_id: int,
        payload: Dict[str, Any],
        *,
        admin_user_id: int,
    ) -> Dict[str, Any]:
        claim = db.session.get(InsuranceClaim, claim_id)
        if not claim:
            raise InsuranceRMAError("Insurance claim not found", status_code=404)

        clean = validate_claim_adjudication_payload(payload)
        allowed, reason = can_transition_claim(claim.status, clean['target_status'])
        if not allowed:
            raise InsuranceRMAError(reason)

        policy = db.session.get(ProtectionPolicy, claim.policy_id)
        if clean['approved_payout'] is not None:
            remaining = max(
                Decimal('0.00'),
                Decimal(str(policy.coverage_limit)) - Decimal(str(policy.utilized_coverage or 0)),
            )
            if clean['approved_payout'] > remaining:
                raise InsuranceRMAError(
                    f"approved_payout ({clean['approved_payout']}) exceeds remaining policy coverage ({remaining})"
                )
            claim.approved_payout = clean['approved_payout']

        now = _utcnow()
        claim.status = clean['target_status']
        if clean['adjudicator_notes']:
            claim.adjudicator_notes = clean['adjudicator_notes']
        claim.adjudicated_by_user_id = admin_user_id
        claim.adjudicated_at = now

        if clean['target_status'] == 'SETTLED':
            claim.settled_at = now
            new_utilized = Decimal(str(policy.utilized_coverage or 0)) + Decimal(str(claim.approved_payout or 0))
            policy.utilized_coverage = new_utilized
            if new_utilized >= Decimal(str(policy.coverage_limit)):
                policy.status = 'EXHAUSTED'

        db.session.commit()
        return claim.to_dict()

    @staticmethod
    def create_rma_order(payload: Dict[str, Any], *, actor_user_id: int) -> Dict[str, Any]:
        clean = validate_rma_payload(payload)
        claim_value = (Decimal(clean['quantity']) * clean['unit_cost']).quantize(Decimal('0.01'))
        order = RMAReturnOrder(
            rma_number=_gen_ref('RMA'),
            oem_vendor_name=clean['oem_vendor_name'],
            oem_ticket_ref=clean['oem_ticket_ref'],
            booking_id=clean['booking_id'],
            spare_part_sku=clean['spare_part_sku'],
            part_description=clean['part_description'],
            serial_or_batch_code=clean['serial_or_batch_code'],
            fault_code=clean['fault_code'],
            quantity=clean['quantity'],
            unit_cost=clean['unit_cost'],
            claim_value=claim_value,
            courier_awb=clean['courier_awb'],
            return_status='INITIATED',
            initiated_by_user_id=actor_user_id,
        )
        db.session.add(order)
        db.session.commit()
        return order.to_dict()

    @staticmethod
    def list_rma_orders(*, vendor: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        query = RMAReturnOrder.query
        if vendor:
            query = query.filter(RMAReturnOrder.oem_vendor_name.ilike(f"%{vendor.strip()}%"))
        if status:
            query = query.filter_by(return_status=status.upper())
        rows = query.order_by(RMAReturnOrder.created_at.desc(), RMAReturnOrder.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def transition_rma_order(rma_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        order = db.session.get(RMAReturnOrder, rma_id)
        if not order:
            raise InsuranceRMAError("OEM RMA order not found", status_code=404)

        clean = validate_rma_transition(payload)
        ok, reason = can_transition_rma(order.return_status, clean['return_status'])
        if not ok:
            raise InsuranceRMAError(reason)

        now = _utcnow()
        order.return_status = clean['return_status']
        if clean['courier_awb']:
            order.courier_awb = clean['courier_awb']
        if clean['oem_ticket_ref']:
            order.oem_ticket_ref = clean['oem_ticket_ref']

        if clean['return_status'] == 'IN_TRANSIT_TO_OEM' and order.dispatched_at is None:
            order.dispatched_at = now
        if clean['return_status'] in ('APPROVED_CREDIT', 'REJECTED_BY_OEM', 'REPLACED'):
            order.oem_resolved_at = now

        db.session.commit()
        return order.to_dict()

    @staticmethod
    def issue_vendor_credit_note(rma_id: int, payload: Dict[str, Any], *, admin_user_id: int) -> Dict[str, Any]:
        order = db.session.get(RMAReturnOrder, rma_id)
        if not order:
            raise InsuranceRMAError("OEM RMA order not found", status_code=404)
        if order.return_status not in ('OEM_INSPECTING', 'IN_TRANSIT_TO_OEM', 'APPROVED_CREDIT'):
            raise InsuranceRMAError(f"Cannot issue vendor credit note for RMA in status {order.return_status}")

        clean = validate_vendor_credit_payload(payload)
        existing_credits = sum((Decimal(str(cn.credit_amount)) for cn in order.credit_notes), Decimal('0.00'))
        if existing_credits + clean['credit_amount'] > Decimal(str(order.claim_value)):
            raise InsuranceRMAError("Total vendor credit amount exceeds RMA claim_value")

        note = VendorRMACreditNote(
            credit_ref=_gen_ref('VCN'),
            rma_order_id=order.id,
            oem_vendor_name=order.oem_vendor_name,
            credit_amount=clean['credit_amount'],
            settlement_mode=clean['settlement_mode'],
            approved_by_user_id=admin_user_id,
            notes=clean['notes'],
        )
        if order.return_status != 'APPROVED_CREDIT':
            order.return_status = 'APPROVED_CREDIT'
            order.oem_resolved_at = _utcnow()

        db.session.add(note)
        db.session.commit()
        return note.to_dict()

    @staticmethod
    def get_summary_analytics() -> Dict[str, Any]:
        policies = ProtectionPolicy.query.all()
        claims = InsuranceClaim.query.all()
        rmas = RMAReturnOrder.query.all()
        credits = VendorRMACreditNote.query.all()

        total_premium = sum((Decimal(str(p.annual_premium)) for p in policies), Decimal('0.00'))
        total_settled = sum((Decimal(str(c.approved_payout)) for c in claims if c.status == 'SETTLED'), Decimal('0.00'))
        total_rma_claim_val = sum((Decimal(str(r.claim_value)) for r in rmas), Decimal('0.00'))
        total_vendor_recovered = sum((Decimal(str(v.credit_amount)) for v in credits), Decimal('0.00'))

        recovery_pct = (
            float((total_vendor_recovered / total_rma_claim_val * Decimal('100')).quantize(Decimal('0.01')))
            if total_rma_claim_val > 0
            else 0.0
        )

        return {
            'policies': {
                'total': len(policies),
                'active': sum(1 for p in policies if p.status == 'ACTIVE'),
                'exhausted': sum(1 for p in policies if p.status == 'EXHAUSTED'),
                'annual_premium_book': float(total_premium),
            },
            'claims': {
                'total': len(claims),
                'pending_review': sum(1 for c in claims if c.status in ('SUBMITTED', 'UNDER_REVIEW', 'SURVEY_REQUIRED')),
                'settled': sum(1 for c in claims if c.status == 'SETTLED'),
                'settled_payout_total': float(total_settled),
            },
            'oem_rma': {
                'total_orders': len(rmas),
                'open_in_pipeline': sum(1 for r in rmas if r.return_status not in ('APPROVED_CREDIT', 'REJECTED_BY_OEM', 'REPLACED')),
                'total_claim_value': float(total_rma_claim_val),
                'recovered_vendor_credit': float(total_vendor_recovered),
                'recovery_pct': recovery_pct,
            },
        }
