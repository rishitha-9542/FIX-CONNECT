"""
FIXCONNECT - Multi-Option Quote Negotiation & Revision Ledger Service
Orchestrates:
- Creating multi-tier quote bundles (OEM vs Certified Aftermarket vs Eco-Refurbished)
- Side-by-side tier comparison & counter-offer feasibility preview
- Customer counter-offer submission & technician accept/revise/reject negotiation
- Final customer tier lock (with 18% GST & INR 199 inspection offset) or
  inspection-only deferral (with INR 199 doorstep fee protection)
- Immutable cryptographic revision audit ledger
- Admin margin leakage, tier conversion & GST analytics
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
import uuid

from backend.extensions import db
from backend.models import Booking, BookingStatusHistory, User
from backend.utils.authz import is_booking_participant, resolve_customer_id, resolve_technician_id
from backend.domains.quote_negotiation.models import (
    QuoteCounterOffer,
    QuoteLockRevision,
    QuoteOptionTier,
    QuotePackageBundle,
    TIER_CODES,
)
from backend.domains.quote_negotiation.quote_pricing_engine import (
    BOOKING_FEE_INR,
    GST_RATE_PCT,
    INSPECTION_FEE_INR,
    ZERO,
    build_tier_comparison_summary,
    compute_inspection_only_deferral,
    compute_tier_pricing,
    generate_multi_tier_matrix,
    generate_quote_lock_hash,
    q2,
)
from backend.domains.quote_negotiation.validators import (
    QuoteConflictError,
    QuoteForbiddenError,
    QuoteNotFoundError,
    QuoteValidationError,
    validate_bundle_expiry,
    validate_bundle_status_filter,
    validate_counter_offer_payload,
    validate_create_bundle_payload,
    validate_defer_payload,
    validate_technician_response_payload,
    validate_tier_comparison_tiers,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


TERMINAL_BUNDLE_STATUSES = {'LOCKED', 'DEFERRED_INSPECTION_ONLY', 'REJECTED', 'EXPIRED'}


class QuoteNegotiationService:
    """Service layer for multi-option quote negotiation and revision ledger."""

    @staticmethod
    def _get_bundle_or_404(bundle_id: int) -> QuotePackageBundle:
        bundle = db.session.get(QuotePackageBundle, bundle_id)
        if not bundle:
            raise QuoteNotFoundError(f"Quote bundle {bundle_id} not found.")
        return bundle

    @staticmethod
    def _ensure_participant(user: User, bundle: QuotePackageBundle) -> None:
        if not user:
            raise QuoteForbiddenError("Authentication required.")
        if user.role == 'ADMIN':
            return
        if not is_booking_participant(user, bundle.booking_id):
            raise QuoteForbiddenError("Access forbidden: you are not a participant of this quote bundle.")

    @staticmethod
    def _include_cogs_for_user(user: User) -> bool:
        return bool(user and user.role in ('TECHNICIAN', 'ADMIN'))

    @staticmethod
    def _record_revision(
        bundle: QuotePackageBundle,
        event_type: str,
        actor_role: str,
        actor_user_id: int | None,
        tier: QuoteOptionTier | None = None,
        taxable_subtotal_inr: Decimal = ZERO,
        gst_amount_inr: Decimal = ZERO,
        inspection_offset_inr: Decimal = ZERO,
        final_payable_inr: Decimal = ZERO,
        margin_leakage_inr: Decimal = ZERO,
        notes: str | None = None,
    ) -> QuoteLockRevision:
        rev_no = (
            db.session.query(db.func.coalesce(db.func.max(QuoteLockRevision.revision_no), 0))
            .filter(QuoteLockRevision.bundle_id == bundle.id)
            .scalar()
        ) + 1
        now = _utcnow()
        selected_code = tier.tier_code if tier else None
        lock_hash = generate_quote_lock_hash(
            bundle_ref=bundle.bundle_ref,
            revision_no=rev_no,
            event_type=event_type,
            selected_tier_code=selected_code,
            taxable_subtotal_inr=taxable_subtotal_inr,
            gst_amount_inr=gst_amount_inr,
            final_payable_inr=final_payable_inr,
            timestamp_iso=now.isoformat(),
        )
        snapshot = {
            'bundle_ref': bundle.bundle_ref,
            'booking_id': bundle.booking_id,
            'bundle_status': bundle.status,
            'event_type': event_type,
            'selected_tier_code': selected_code,
            'taxable_subtotal_inr': float(q2(taxable_subtotal_inr)),
            'gst_amount_inr': float(q2(gst_amount_inr)),
            'booking_fee_inr': float(BOOKING_FEE_INR),
            'inspection_fee_inr': float(INSPECTION_FEE_INR),
            'inspection_offset_inr': float(q2(inspection_offset_inr)),
            'final_payable_inr': float(q2(final_payable_inr)),
            'margin_leakage_inr': float(q2(margin_leakage_inr)),
            'tiers': [t.to_dict(include_cogs=False) for t in bundle.tiers.all()],
        }
        rev = QuoteLockRevision(
            revision_ref=f"QREV-{bundle.id:04d}-R{rev_no:02d}-{uuid.uuid4().hex[:6].upper()}",
            bundle_id=bundle.id,
            tier_id=tier.id if tier else None,
            revision_no=rev_no,
            event_type=event_type,
            actor_role=actor_role,
            actor_user_id=actor_user_id,
            selected_tier_code=selected_code,
            taxable_subtotal_inr=q2(taxable_subtotal_inr),
            gst_amount_inr=q2(gst_amount_inr),
            inspection_fee_inr=INSPECTION_FEE_INR,
            inspection_offset_inr=q2(inspection_offset_inr),
            final_payable_inr=q2(final_payable_inr),
            margin_leakage_inr=q2(margin_leakage_inr),
            lock_hash=lock_hash,
            snapshot_json=json.dumps(snapshot, sort_keys=True),
            notes=notes,
            created_at=now,
        )
        db.session.add(rev)
        bundle.active_revision_no = rev_no
        return rev

    # ------------------------------------------------------------------
    # 1. Create Multi-Tier Quote Bundle
    # ------------------------------------------------------------------
    @staticmethod
    def create_bundle(actor: User, payload: dict) -> dict:
        data = validate_create_bundle_payload(payload)
        booking = db.session.get(Booking, data['booking_id'])
        if not booking:
            raise QuoteNotFoundError(f"Booking '{data['booking_id']}' not found.")

        if actor.role == 'TECHNICIAN':
            tech_id = resolve_technician_id(actor)
            if not tech_id or booking.technician_id != tech_id:
                raise QuoteForbiddenError("You are not the assigned technician for this booking.")
        elif actor.role != 'ADMIN':
            raise QuoteForbiddenError("Only assigned technicians or admins can create quote bundles.")

        existing_active = QuotePackageBundle.query.filter(
            QuotePackageBundle.booking_id == booking.id,
            QuotePackageBundle.status.in_(('OPEN', 'NEGOTIATING', 'LOCKED')),
        ).first()
        if existing_active:
            raise QuoteConflictError(
                f"Booking '{booking.id}' already has an active/locked quote bundle ({existing_active.bundle_ref})."
            )

        now = _utcnow()
        expires_at = now + timedelta(hours=data['expires_in_hours'])
        category = data['appliance_category'] or booking.device_category or 'APPLIANCE'

        bundle = QuotePackageBundle(
            bundle_ref=f"QBND-{booking.id}-{uuid.uuid4().hex[:6].upper()}",
            booking_id=booking.id,
            customer_id=booking.customer_id,
            technician_id=booking.technician_id,
            appliance_category=category,
            diagnosis_summary=data['diagnosis_summary'],
            parts_count=data['parts_count'],
            booking_fee_inr=BOOKING_FEE_INR,
            inspection_fee_inr=INSPECTION_FEE_INR,
            gst_rate_pct=GST_RATE_PCT,
            status='OPEN',
            active_revision_no=1,
            max_negotiation_rounds=data['max_negotiation_rounds'],
            expires_at=expires_at,
        )
        db.session.add(bundle)
        db.session.flush()

        matrix = generate_multi_tier_matrix(
            oem_base_parts_cost_inr=data['oem_base_parts_cost_inr'],
            labor_cost_inr=data['labor_cost_inr'],
            parts_count=data['parts_count'],
            oem_wholesale_cogs_inr=data['oem_wholesale_cogs_inr'],
            tier_overrides=data['tier_overrides'],
        )
        allowed_codes = set(data['custom_tier_codes'])
        created_tiers = []
        for item in matrix:
            if item['tier_code'] not in allowed_codes:
                continue
            tier = QuoteOptionTier(
                tier_ref=f"QTIR-{bundle.id:04d}-{item['tier_code'][:3]}-{uuid.uuid4().hex[:4].upper()}",
                bundle_id=bundle.id,
                tier_code=item['tier_code'],
                tier_label=item['tier_label'],
                parts_description=item['parts_description'],
                parts_count=item['parts_count'],
                warranty_days=item['warranty_days'],
                estimated_turnaround_hours=item['estimated_turnaround_hours'],
                base_parts_cost_inr=item['base_parts_cost_inr'],
                bundle_discount_pct=item['bundle_discount_pct'],
                bundle_discount_inr=item['bundle_discount_inr'],
                net_parts_cost_inr=item['net_parts_cost_inr'],
                labor_cost_inr=item['labor_cost_inr'],
                counter_discount_inr=item['counter_discount_inr'],
                taxable_subtotal_inr=item['taxable_subtotal_inr'],
                gst_rate_pct=item['gst_rate_pct'],
                gst_amount_inr=item['gst_amount_inr'],
                gross_repair_total_inr=item['gross_repair_total_inr'],
                inspection_offset_inr=item['inspection_offset_inr'],
                net_payable_inr=item['net_payable_inr'],
                wholesale_cogs_inr=item['wholesale_cogs_inr'],
                margin_inr=item['margin_inr'],
                margin_pct=item['margin_pct'],
                is_recommended=item['is_recommended'],
                status='AVAILABLE',
            )
            db.session.add(tier)
            created_tiers.append(tier)
        db.session.flush()

        validate_tier_comparison_tiers(created_tiers)

        default_tier = next((t for t in created_tiers if t.is_recommended), created_tiers[0])
        QuoteNegotiationService._record_revision(
            bundle=bundle,
            event_type='BUNDLE_CREATED',
            actor_role=actor.role,
            actor_user_id=actor.id,
            tier=default_tier,
            taxable_subtotal_inr=Decimal(str(default_tier.taxable_subtotal_inr)),
            gst_amount_inr=Decimal(str(default_tier.gst_amount_inr)),
            inspection_offset_inr=Decimal(str(default_tier.inspection_offset_inr)),
            final_payable_inr=Decimal(str(default_tier.net_payable_inr)),
            margin_leakage_inr=ZERO,
            notes=f"Created {len(created_tiers)}-tier quote bundle for booking {booking.id}.",
        )

        if booking.status in ('INSPECTION_COMPLETED', 'ESTIMATE_GIVEN', 'INSPECTION_STARTED'):
            prev_status = booking.status
            booking.status = 'WAITING_FOR_APPROVAL'
            db.session.add(
                BookingStatusHistory(
                    booking_id=booking.id,
                    from_status=prev_status,
                    to_status='WAITING_FOR_APPROVAL',
                    changed_by_user_id=actor.id,
                    notes=f"Multi-tier quote bundle {bundle.bundle_ref} issued for comparison.",
                )
            )

        db.session.commit()
        return bundle.to_dict(
            include_tiers=True,
            include_counter_offers=True,
            include_revisions=True,
            include_cogs=QuoteNegotiationService._include_cogs_for_user(actor),
        )

    # ------------------------------------------------------------------
    # 2. List & Fetch Bundles & Side-by-Side Comparison
    # ------------------------------------------------------------------
    @staticmethod
    def list_bundles(actor: User, booking_id: str | None = None, status: str | None = None) -> list[dict]:
        norm_status = validate_bundle_status_filter(status)
        query = QuotePackageBundle.query
        if actor.role == 'CUSTOMER':
            cust_id = resolve_customer_id(actor)
            if cust_id is None:
                return []
            query = query.filter(QuotePackageBundle.customer_id == cust_id)
        elif actor.role == 'TECHNICIAN':
            tech_id = resolve_technician_id(actor)
            if tech_id is None:
                return []
            query = query.filter(QuotePackageBundle.technician_id == tech_id)
        elif actor.role != 'ADMIN':
            raise QuoteForbiddenError("Unauthorized role.")

        if booking_id:
            query = query.filter(QuotePackageBundle.booking_id == booking_id.strip())
        if norm_status:
            query = query.filter(QuotePackageBundle.status == norm_status)

        bundles = query.order_by(QuotePackageBundle.id.desc()).all()
        show_cogs = QuoteNegotiationService._include_cogs_for_user(actor)
        return [b.to_dict(include_tiers=True, include_cogs=show_cogs) for b in bundles]

    @staticmethod
    def get_bundle(actor: User, bundle_id: int) -> dict:
        bundle = QuoteNegotiationService._get_bundle_or_404(bundle_id)
        QuoteNegotiationService._ensure_participant(actor, bundle)
        show_cogs = QuoteNegotiationService._include_cogs_for_user(actor)
        return bundle.to_dict(
            include_tiers=True,
            include_counter_offers=True,
            include_revisions=True,
            include_cogs=show_cogs,
        )

    @staticmethod
    def get_bundle_by_booking(actor: User, booking_id: str) -> dict:
        if not is_booking_participant(actor, booking_id):
            booking = db.session.get(Booking, booking_id)
            if not booking:
                raise QuoteNotFoundError(f"Booking '{booking_id}' not found.")
            raise QuoteForbiddenError("Access forbidden for this booking.")

        bundle = (
            QuotePackageBundle.query.filter_by(booking_id=booking_id)
            .order_by(QuotePackageBundle.id.desc())
            .first()
        )
        if not bundle:
            raise QuoteNotFoundError(f"No quote bundle found for booking '{booking_id}'.")

        show_cogs = QuoteNegotiationService._include_cogs_for_user(actor)
        return bundle.to_dict(
            include_tiers=True,
            include_counter_offers=True,
            include_revisions=True,
            include_cogs=show_cogs,
        )

    @staticmethod
    def compare_bundle_tiers(actor: User, bundle_id: int) -> dict:
        bundle = QuoteNegotiationService._get_bundle_or_404(bundle_id)
        QuoteNegotiationService._ensure_participant(actor, bundle)
        tiers = bundle.tiers.all()
        validate_tier_comparison_tiers(tiers)
        summary = build_tier_comparison_summary(tiers)
        summary['bundle_id'] = bundle.id
        summary['bundle_ref'] = bundle.bundle_ref
        summary['booking_id'] = bundle.booking_id
        summary['status'] = bundle.status
        summary['expires_at'] = bundle.expires_at.isoformat() if bundle.expires_at else None
        return summary

    # ------------------------------------------------------------------
    # 3. Counter-Offer Preview & Submission (Customer)
    # ------------------------------------------------------------------
    @staticmethod
    def preview_counter_offer(actor: User, bundle_id: int, tier_id: int, payload: dict) -> dict:
        bundle = QuoteNegotiationService._get_bundle_or_404(bundle_id)
        QuoteNegotiationService._ensure_participant(actor, bundle)
        validate_bundle_expiry(bundle.expires_at)

        tier = QuoteOptionTier.query.filter_by(id=tier_id, bundle_id=bundle.id).first()
        if not tier:
            raise QuoteNotFoundError(f"Tier {tier_id} not found in bundle {bundle_id}.")

        validated = validate_counter_offer_payload(tier, payload, enforce_guardrails=False)
        analysis = validated['analysis']
        res = {
            'tier_id': tier.id,
            'tier_code': tier.tier_code,
            'original_subtotal_inr': float(analysis['original_subtotal_inr']),
            'proposed_subtotal_inr': float(analysis['proposed_subtotal_inr']),
            'discount_inr': float(analysis['discount_inr']),
            'requested_discount_pct': float(analysis['requested_discount_pct']),
            'proposed_gst_inr': float(analysis['proposed_gst_inr']),
            'proposed_gross_total_inr': float(analysis['proposed_gross_total_inr']),
            'inspection_offset_inr': float(analysis['inspection_offset_inr']),
            'proposed_net_payable_inr': float(analysis['proposed_net_payable_inr']),
            'feasibility_grade': analysis['feasibility_grade'],
            'is_feasible': analysis['is_feasible'],
            'tier_max_discount_pct': float(analysis['tier_max_discount_pct']),
        }
        if QuoteNegotiationService._include_cogs_for_user(actor):
            res['projected_margin_inr'] = float(analysis['projected_margin_inr'])
            res['projected_margin_pct'] = analysis['projected_margin_pct']
        return res

    @staticmethod
    def submit_counter_offer(actor: User, bundle_id: int, tier_id: int, payload: dict) -> dict:
        bundle = QuoteNegotiationService._get_bundle_or_404(bundle_id)
        QuoteNegotiationService._ensure_participant(actor, bundle)
        if actor.role not in ('CUSTOMER', 'ADMIN'):
            raise QuoteForbiddenError("Only customers or admins can submit customer counter-offers.")
        if bundle.status in TERMINAL_BUNDLE_STATUSES:
            raise QuoteConflictError(f"Cannot negotiate bundle in terminal status '{bundle.status}'.")

        validate_bundle_expiry(bundle.expires_at)

        tier = QuoteOptionTier.query.filter_by(id=tier_id, bundle_id=bundle.id).first()
        if not tier:
            raise QuoteNotFoundError(f"Tier {tier_id} not found in bundle {bundle_id}.")

        pending_exists = QuoteCounterOffer.query.filter_by(
            bundle_id=bundle.id, tier_id=tier.id, status='PENDING'
        ).first()
        if pending_exists:
            raise QuoteConflictError(
                f"Tier {tier.tier_code} already has a pending counter-offer ({pending_exists.offer_ref})."
            )

        existing_rounds = QuoteCounterOffer.query.filter_by(
            bundle_id=bundle.id, tier_id=tier.id
        ).count()
        if existing_rounds >= bundle.max_negotiation_rounds:
            raise QuoteConflictError(
                f"Maximum negotiation rounds ({bundle.max_negotiation_rounds}) reached for {tier.tier_code}."
            )

        validated = validate_counter_offer_payload(tier, payload, enforce_guardrails=True)
        analysis = validated['analysis']
        round_no = existing_rounds + 1

        offer = QuoteCounterOffer(
            offer_ref=f"QCO-{bundle.id:04d}-T{tier.id}-R{round_no}-{uuid.uuid4().hex[:4].upper()}",
            bundle_id=bundle.id,
            tier_id=tier.id,
            round_number=round_no,
            initiated_by_role='CUSTOMER',
            actor_user_id=actor.id,
            original_subtotal_inr=analysis['original_subtotal_inr'],
            proposed_subtotal_inr=analysis['proposed_subtotal_inr'],
            requested_discount_pct=analysis['requested_discount_pct'],
            proposed_gst_inr=analysis['proposed_gst_inr'],
            proposed_gross_total_inr=analysis['proposed_gross_total_inr'],
            proposed_net_payable_inr=analysis['proposed_net_payable_inr'],
            projected_margin_inr=analysis['projected_margin_inr'],
            projected_margin_pct=analysis['projected_margin_pct'],
            feasibility_grade=analysis['feasibility_grade'],
            status='PENDING',
            customer_note=validated['note'],
        )
        db.session.add(offer)
        bundle.status = 'NEGOTIATING'
        tier.status = 'NEGOTIATING'
        db.session.flush()

        QuoteNegotiationService._record_revision(
            bundle=bundle,
            event_type='COUNTER_SUBMITTED',
            actor_role=actor.role,
            actor_user_id=actor.id,
            tier=tier,
            taxable_subtotal_inr=analysis['proposed_subtotal_inr'],
            gst_amount_inr=analysis['proposed_gst_inr'],
            inspection_offset_inr=analysis['inspection_offset_inr'],
            final_payable_inr=analysis['proposed_net_payable_inr'],
            margin_leakage_inr=analysis['discount_inr'],
            notes=validated['note'] or f"Customer counter-offer round {round_no} on {tier.tier_code}.",
        )
        db.session.commit()
        return offer.to_dict(include_cogs=QuoteNegotiationService._include_cogs_for_user(actor))

    @staticmethod
    def list_counter_offers(actor: User, bundle_id: int) -> list[dict]:
        bundle = QuoteNegotiationService._get_bundle_or_404(bundle_id)
        QuoteNegotiationService._ensure_participant(actor, bundle)
        show_cogs = QuoteNegotiationService._include_cogs_for_user(actor)
        return [c.to_dict(include_cogs=show_cogs) for c in bundle.counter_offers.all()]

    # ------------------------------------------------------------------
    # 4. Technician Respond to Counter-Offer (Accept / Revise / Reject)
    # ------------------------------------------------------------------
    @staticmethod
    def respond_to_counter_offer(actor: User, offer_id: int, payload: dict) -> dict:
        offer = db.session.get(QuoteCounterOffer, offer_id)
        if not offer:
            raise QuoteNotFoundError(f"Counter-offer {offer_id} not found.")

        bundle = QuoteNegotiationService._get_bundle_or_404(offer.bundle_id)
        QuoteNegotiationService._ensure_participant(actor, bundle)
        if actor.role not in ('TECHNICIAN', 'ADMIN'):
            raise QuoteForbiddenError("Only the assigned technician or admin can respond to counter-offers.")
        if bundle.status in TERMINAL_BUNDLE_STATUSES:
            raise QuoteConflictError(f"Bundle '{bundle.bundle_ref}' is already finalized ({bundle.status}).")
        validate_bundle_expiry(bundle.expires_at)

        if offer.status != 'PENDING':
            raise QuoteConflictError(f"Counter-offer '{offer.offer_ref}' is already '{offer.status}'.")

        tier = db.session.get(QuoteOptionTier, offer.tier_id)
        if not tier:
            raise QuoteNotFoundError("Associated quote tier not found.")

        resp_data = validate_technician_response_payload(payload)
        action = resp_data['action']
        now = _utcnow()

        pre_counter_subtotal = q2(
            Decimal(str(tier.net_parts_cost_inr)) + Decimal(str(tier.labor_cost_inr))
        )

        if action == 'ACCEPT':
            discount_inr = q2(pre_counter_subtotal - Decimal(str(offer.proposed_subtotal_inr)))
            updated = compute_tier_pricing(
                tier_code=tier.tier_code,
                base_parts_cost_inr=Decimal(str(tier.base_parts_cost_inr)),
                labor_cost_inr=Decimal(str(tier.labor_cost_inr)),
                parts_count=tier.parts_count,
                bundle_discount_pct_override=Decimal(str(tier.bundle_discount_pct)),
                counter_discount_inr=discount_inr,
                wholesale_cogs_inr=Decimal(str(tier.wholesale_cogs_inr)),
                apply_inspection_offset=True,
            )
            tier.counter_discount_inr = updated['counter_discount_inr']
            tier.taxable_subtotal_inr = updated['taxable_subtotal_inr']
            tier.gst_amount_inr = updated['gst_amount_inr']
            tier.gross_repair_total_inr = updated['gross_repair_total_inr']
            tier.inspection_offset_inr = updated['inspection_offset_inr']
            tier.net_payable_inr = updated['net_payable_inr']
            tier.margin_inr = updated['margin_inr']
            tier.margin_pct = updated['margin_pct']
            tier.status = 'AVAILABLE'

            offer.status = 'ACCEPTED'
            offer.technician_response_note = resp_data['note']
            offer.responded_by_user_id = actor.id
            offer.responded_at = now

            QuoteNegotiationService._record_revision(
                bundle=bundle,
                event_type='COUNTER_ACCEPTED',
                actor_role=actor.role,
                actor_user_id=actor.id,
                tier=tier,
                taxable_subtotal_inr=updated['taxable_subtotal_inr'],
                gst_amount_inr=updated['gst_amount_inr'],
                inspection_offset_inr=updated['inspection_offset_inr'],
                final_payable_inr=updated['net_payable_inr'],
                margin_leakage_inr=discount_inr,
                notes=resp_data['note'] or f"Technician accepted counter-offer {offer.offer_ref}.",
            )

        elif action == 'REVISE':
            rev_payload = {
                'proposed_subtotal_inr': resp_data['revised_subtotal_inr'],
                'requested_discount_pct': resp_data['revised_discount_pct'],
                'note': resp_data['note'],
            }
            validated_rev = validate_counter_offer_payload(tier, rev_payload, enforce_guardrails=True)
            rev_analysis = validated_rev['analysis']

            offer.status = 'COUNTERED'
            offer.technician_response_note = resp_data['note']
            offer.responded_by_user_id = actor.id
            offer.responded_at = now

            # Apply technician's revised quote immediately onto tier and log counter-proposal
            tech_discount = rev_analysis['discount_inr']
            updated = compute_tier_pricing(
                tier_code=tier.tier_code,
                base_parts_cost_inr=Decimal(str(tier.base_parts_cost_inr)),
                labor_cost_inr=Decimal(str(tier.labor_cost_inr)),
                parts_count=tier.parts_count,
                bundle_discount_pct_override=Decimal(str(tier.bundle_discount_pct)),
                counter_discount_inr=tech_discount,
                wholesale_cogs_inr=Decimal(str(tier.wholesale_cogs_inr)),
                apply_inspection_offset=True,
            )
            tier.counter_discount_inr = updated['counter_discount_inr']
            tier.taxable_subtotal_inr = updated['taxable_subtotal_inr']
            tier.gst_amount_inr = updated['gst_amount_inr']
            tier.gross_repair_total_inr = updated['gross_repair_total_inr']
            tier.inspection_offset_inr = updated['inspection_offset_inr']
            tier.net_payable_inr = updated['net_payable_inr']
            tier.margin_inr = updated['margin_inr']
            tier.margin_pct = updated['margin_pct']
            tier.status = 'AVAILABLE'

            QuoteNegotiationService._record_revision(
                bundle=bundle,
                event_type='COUNTER_REVISED',
                actor_role=actor.role,
                actor_user_id=actor.id,
                tier=tier,
                taxable_subtotal_inr=updated['taxable_subtotal_inr'],
                gst_amount_inr=updated['gst_amount_inr'],
                inspection_offset_inr=updated['inspection_offset_inr'],
                final_payable_inr=updated['net_payable_inr'],
                margin_leakage_inr=tech_discount,
                notes=resp_data['note'] or f"Technician revised quote on {tier.tier_code} to INR {updated['net_payable_inr']}.",
            )

        else:  # REJECT
            offer.status = 'REJECTED'
            offer.technician_response_note = resp_data['note']
            offer.responded_by_user_id = actor.id
            offer.responded_at = now
            tier.status = 'AVAILABLE'

            QuoteNegotiationService._record_revision(
                bundle=bundle,
                event_type='COUNTER_REJECTED',
                actor_role=actor.role,
                actor_user_id=actor.id,
                tier=tier,
                taxable_subtotal_inr=Decimal(str(tier.taxable_subtotal_inr)),
                gst_amount_inr=Decimal(str(tier.gst_amount_inr)),
                inspection_offset_inr=Decimal(str(tier.inspection_offset_inr)),
                final_payable_inr=Decimal(str(tier.net_payable_inr)),
                margin_leakage_inr=Decimal(str(tier.counter_discount_inr)),
                notes=resp_data['note'] or f"Technician rejected counter-offer {offer.offer_ref}.",
            )

        db.session.commit()
        show_cogs = QuoteNegotiationService._include_cogs_for_user(actor)
        return {
            'offer': offer.to_dict(include_cogs=show_cogs),
            'tier': tier.to_dict(include_cogs=show_cogs),
            'bundle_status': bundle.status,
        }

    # ------------------------------------------------------------------
    # 5. Customer Final Tier Lock (Approved Repair)
    # ------------------------------------------------------------------
    @staticmethod
    def lock_tier(actor: User, bundle_id: int, payload: dict) -> dict:
        bundle = QuoteNegotiationService._get_bundle_or_404(bundle_id)
        QuoteNegotiationService._ensure_participant(actor, bundle)
        if actor.role not in ('CUSTOMER', 'ADMIN'):
            raise QuoteForbiddenError("Only the customer or an admin can lock a quote tier.")
        if bundle.status in TERMINAL_BUNDLE_STATUSES:
            raise QuoteConflictError(f"Bundle '{bundle.bundle_ref}' is already finalized ({bundle.status}).")
        validate_bundle_expiry(bundle.expires_at)

        payload = payload if isinstance(payload, dict) else {}
        tier_id = payload.get('tier_id')
        tier_code = payload.get('tier_code')

        tier = None
        if tier_id is not None:
            tier = QuoteOptionTier.query.filter_by(id=int(tier_id), bundle_id=bundle.id).first()
        elif tier_code:
            norm_code = str(tier_code).strip().upper()
            if norm_code not in TIER_CODES:
                raise QuoteValidationError(f"Invalid tier_code '{tier_code}'.")
            tier = QuoteOptionTier.query.filter_by(tier_code=norm_code, bundle_id=bundle.id).first()
        else:
            raise QuoteValidationError("Provide tier_id or tier_code to lock quote.")

        if not tier:
            raise QuoteNotFoundError("Selected quote option tier not found in this bundle.")

        now = _utcnow()
        # Expire/reject any lingering pending counter-offers
        for co in QuoteCounterOffer.query.filter_by(bundle_id=bundle.id, status='PENDING').all():
            co.status = 'EXPIRED'
            co.responded_at = now

        for t in bundle.tiers.all():
            t.status = 'LOCKED' if t.id == tier.id else 'REJECTED'

        bundle.status = 'LOCKED'
        bundle.locked_tier_id = tier.id
        bundle.locked_total_inr = q2(tier.gross_repair_total_inr)
        bundle.locked_gst_inr = q2(tier.gst_amount_inr)
        bundle.final_payable_inr = q2(tier.net_payable_inr)
        bundle.locked_at = now

        margin_leakage = q2(
            Decimal(str(tier.bundle_discount_inr)) + Decimal(str(tier.counter_discount_inr))
        )
        rev = QuoteNegotiationService._record_revision(
            bundle=bundle,
            event_type='TIER_LOCKED',
            actor_role=actor.role,
            actor_user_id=actor.id,
            tier=tier,
            taxable_subtotal_inr=Decimal(str(tier.taxable_subtotal_inr)),
            gst_amount_inr=Decimal(str(tier.gst_amount_inr)),
            inspection_offset_inr=Decimal(str(tier.inspection_offset_inr)),
            final_payable_inr=Decimal(str(tier.net_payable_inr)),
            margin_leakage_inr=margin_leakage,
            notes=str(payload.get('notes') or f"Customer locked {tier.tier_code} tier.").strip()[:500],
        )

        booking = db.session.get(Booking, bundle.booking_id)
        if booking and booking.status in ('WAITING_FOR_APPROVAL', 'ESTIMATE_GIVEN', 'INSPECTION_COMPLETED'):
            prev = booking.status
            booking.status = 'REPAIR_APPROVED'
            db.session.add(
                BookingStatusHistory(
                    booking_id=booking.id,
                    from_status=prev,
                    to_status='REPAIR_APPROVED',
                    changed_by_user_id=actor.id,
                    notes=f"Quote locked on {tier.tier_code} ({bundle.bundle_ref}); Net payable INR {tier.net_payable_inr} after INR 199 inspection offset.",
                )
            )

        db.session.commit()
        show_cogs = QuoteNegotiationService._include_cogs_for_user(actor)
        return {
            'bundle': bundle.to_dict(include_tiers=True, include_cogs=show_cogs),
            'locked_tier': tier.to_dict(include_cogs=show_cogs),
            'lock_revision': rev.to_dict(),
        }

    # ------------------------------------------------------------------
    # 6. Customer Defer / Reject All (INR 199 Doorstep Inspection Fee Protection)
    # ------------------------------------------------------------------
    @staticmethod
    def defer_or_reject_bundle(actor: User, bundle_id: int, payload: dict) -> dict:
        bundle = QuoteNegotiationService._get_bundle_or_404(bundle_id)
        QuoteNegotiationService._ensure_participant(actor, bundle)
        if actor.role not in ('CUSTOMER', 'ADMIN'):
            raise QuoteForbiddenError("Only the customer or an admin can defer or reject quotes.")
        if bundle.status in TERMINAL_BUNDLE_STATUSES:
            raise QuoteConflictError(f"Bundle '{bundle.bundle_ref}' is already finalized ({bundle.status}).")

        defer_data = validate_defer_payload(payload)
        protected = compute_inspection_only_deferral()
        now = _utcnow()

        for co in QuoteCounterOffer.query.filter_by(bundle_id=bundle.id, status='PENDING').all():
            co.status = 'REJECTED'
            co.responded_at = now

        is_reject = defer_data['decision'] == 'REJECT'
        bundle.status = 'REJECTED' if is_reject else 'DEFERRED_INSPECTION_ONLY'
        bundle.locked_tier_id = None
        bundle.locked_total_inr = protected['final_payable_inr']
        bundle.locked_gst_inr = ZERO
        bundle.final_payable_inr = protected['final_payable_inr']
        bundle.locked_at = now

        for t in bundle.tiers.all():
            t.status = 'REJECTED' if is_reject else 'DEFERRED'

        event_type = 'BUNDLE_REJECTED' if is_reject else 'DEFERRED_INSPECTION_ONLY'
        rev = QuoteNegotiationService._record_revision(
            bundle=bundle,
            event_type=event_type,
            actor_role=actor.role,
            actor_user_id=actor.id,
            tier=None,
            taxable_subtotal_inr=ZERO,
            gst_amount_inr=ZERO,
            inspection_offset_inr=ZERO,
            final_payable_inr=protected['final_payable_inr'],
            margin_leakage_inr=ZERO,
            notes=defer_data['reason'] or "Customer deferred repair; INR 199 doorstep inspection fee protected.",
        )

        booking = db.session.get(Booking, bundle.booking_id)
        if booking and booking.status in ('WAITING_FOR_APPROVAL', 'ESTIMATE_GIVEN', 'INSPECTION_COMPLETED'):
            prev = booking.status
            booking.status = 'CUSTOMER_DEFERRED'
            db.session.add(
                BookingStatusHistory(
                    booking_id=booking.id,
                    from_status=prev,
                    to_status='CUSTOMER_DEFERRED',
                    changed_by_user_id=actor.id,
                    notes=f"Repair {defer_data['decision'].lower()}ed via {bundle.bundle_ref}; INR 199.00 inspection fee applies.",
                )
            )

        db.session.commit()
        return {
            'bundle': bundle.to_dict(include_tiers=True, include_cogs=False),
            'deferral_protection': {
                k: (float(v) if isinstance(v, Decimal) else v)
                for k, v in protected.items()
            },
            'lock_revision': rev.to_dict(),
        }

    # ------------------------------------------------------------------
    # 7. Revision Audit Timeline & Manual Expiry
    # ------------------------------------------------------------------
    @staticmethod
    def get_revision_timeline(actor: User, bundle_id: int) -> dict:
        bundle = QuoteNegotiationService._get_bundle_or_404(bundle_id)
        QuoteNegotiationService._ensure_participant(actor, bundle)
        revisions = [r.to_dict() for r in bundle.revisions.all()]
        return {
            'bundle_id': bundle.id,
            'bundle_ref': bundle.bundle_ref,
            'booking_id': bundle.booking_id,
            'status': bundle.status,
            'revision_count': len(revisions),
            'revisions': revisions,
        }

    @staticmethod
    def expire_bundle(actor: User, bundle_id: int) -> dict:
        bundle = QuoteNegotiationService._get_bundle_or_404(bundle_id)
        QuoteNegotiationService._ensure_participant(actor, bundle)
        if actor.role not in ('TECHNICIAN', 'ADMIN'):
            raise QuoteForbiddenError("Only technician or admin can expire a quote bundle.")
        if bundle.status in TERMINAL_BUNDLE_STATUSES:
            raise QuoteConflictError(f"Bundle is already in terminal status '{bundle.status}'.")

        now = _utcnow()
        bundle.status = 'EXPIRED'
        for co in QuoteCounterOffer.query.filter_by(bundle_id=bundle.id, status='PENDING').all():
            co.status = 'EXPIRED'
            co.responded_at = now
        for t in bundle.tiers.all():
            t.status = 'REJECTED'

        rev = QuoteNegotiationService._record_revision(
            bundle=bundle,
            event_type='BUNDLE_EXPIRED',
            actor_role=actor.role,
            actor_user_id=actor.id,
            tier=None,
            final_payable_inr=INSPECTION_FEE_INR,
            notes="Quote bundle marked expired; INR 199 inspection fee remains protected.",
        )
        db.session.commit()
        return {
            'bundle': bundle.to_dict(include_tiers=False),
            'lock_revision': rev.to_dict(),
        }

    # ------------------------------------------------------------------
    # 8. Admin Margin Leakage, Tier Conversion & GST Analytics
    # ------------------------------------------------------------------
    @staticmethod
    def get_margin_leakage_analytics(appliance_category: str | None = None) -> dict:
        bundle_q = QuotePackageBundle.query
        if appliance_category:
            bundle_q = bundle_q.filter(QuotePackageBundle.appliance_category == appliance_category.strip())
        bundles = bundle_q.all()
        bundle_ids = [b.id for b in bundles]

        total_bundles = len(bundles)
        locked_bundles = [b for b in bundles if b.status == 'LOCKED']
        deferred_bundles = [
            b for b in bundles if b.status in ('DEFERRED_INSPECTION_ONLY', 'REJECTED')
        ]

        tier_conversion = {
            code: {'locked_count': 0, 'conversion_share_pct': 0.0, 'locked_revenue_inr': 0.0}
            for code in TIER_CODES
        }
        total_locked_revenue = ZERO
        total_locked_gst = ZERO
        total_bundle_discount_leakage = ZERO
        total_counter_discount_leakage = ZERO
        total_margin_inr = ZERO
        total_taxable_locked = ZERO

        for b in locked_bundles:
            if b.locked_tier_id:
                tier = db.session.get(QuoteOptionTier, b.locked_tier_id)
                if tier and tier.tier_code in tier_conversion:
                    entry = tier_conversion[tier.tier_code]
                    entry['locked_count'] += 1
                    entry['locked_revenue_inr'] = float(
                        q2(Decimal(str(entry['locked_revenue_inr'])) + Decimal(str(tier.net_payable_inr)))
                    )
                    total_locked_revenue = q2(total_locked_revenue + Decimal(str(tier.net_payable_inr)))
                    total_locked_gst = q2(total_locked_gst + Decimal(str(tier.gst_amount_inr)))
                    total_bundle_discount_leakage = q2(
                        total_bundle_discount_leakage + Decimal(str(tier.bundle_discount_inr))
                    )
                    total_counter_discount_leakage = q2(
                        total_counter_discount_leakage + Decimal(str(tier.counter_discount_inr))
                    )
                    total_margin_inr = q2(total_margin_inr + Decimal(str(tier.margin_inr)))
                    total_taxable_locked = q2(total_taxable_locked + Decimal(str(tier.taxable_subtotal_inr)))

        locked_count = len(locked_bundles)
        if locked_count > 0:
            for code in TIER_CODES:
                tier_conversion[code]['conversion_share_pct'] = round(
                    (tier_conversion[code]['locked_count'] / locked_count) * 100.0, 2
                )

        offers = (
            QuoteCounterOffer.query.filter(QuoteCounterOffer.bundle_id.in_(bundle_ids)).all()
            if bundle_ids
            else []
        )
        avg_discount_pct = (
            round(sum(float(o.requested_discount_pct) for o in offers) / len(offers), 2)
            if offers
            else 0.0
        )
        accepted_offers = sum(1 for o in offers if o.status == 'ACCEPTED')
        realized_margin_pct = (
            float(q2((total_margin_inr / total_taxable_locked) * Decimal('100.00')))
            if total_taxable_locked > ZERO
            else 0.0
        )

        return {
            'total_bundles': total_bundles,
            'locked_bundles': locked_count,
            'deferred_or_rejected_bundles': len(deferred_bundles),
            'open_or_negotiating_bundles': sum(
                1 for b in bundles if b.status in ('OPEN', 'NEGOTIATING')
            ),
            'tier_conversion': tier_conversion,
            'counter_offer_metrics': {
                'total_offers': len(offers),
                'accepted_offers': accepted_offers,
                'acceptance_rate_pct': round((accepted_offers / len(offers)) * 100.0, 2) if offers else 0.0,
                'avg_requested_discount_pct': avg_discount_pct,
            },
            'financial_summary': {
                'total_locked_net_payable_inr': float(total_locked_revenue),
                'total_locked_gst_18pct_inr': float(total_locked_gst),
                'total_bundle_discount_leakage_inr': float(total_bundle_discount_leakage),
                'total_counter_discount_leakage_inr': float(total_counter_discount_leakage),
                'total_discount_leakage_inr': float(
                    q2(total_bundle_discount_leakage + total_counter_discount_leakage)
                ),
                'realized_gross_margin_inr': float(total_margin_inr),
                'realized_gross_margin_pct': realized_margin_pct,
                'protected_inspection_only_revenue_inr': float(
                    q2(Decimal(len(deferred_bundles)) * INSPECTION_FEE_INR)
                ),
            },
        }
