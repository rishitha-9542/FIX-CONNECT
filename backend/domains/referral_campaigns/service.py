"""
FIXCONNECT - Referral & Promotional Campaigns Service Layer
Orchestrates loyalty default syncing, campaign CRUD/lifecycle, deterministic
coupon quote validation, atomic redemption logging, and ROI analytics.
"""

import csv
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import io
import json
import uuid

from backend.extensions import db
from backend.models import User
from backend.services.customer_loyalty_rewards_service import CustomerLoyaltyRewardsService
from backend.domains.referral_campaigns.campaign_engine import (
    build_campaign_spec_from_loyalty_coupon,
    compute_campaign_analytics,
    evaluate_campaign_quote,
    is_campaign_exhausted,
)
from backend.domains.referral_campaigns.models import (
    CAMPAIGN_CHANNELS,
    CAMPAIGN_STATUSES,
    CampaignCouponCode,
    PromoCampaign,
    PromoRedemptionLog,
)
from backend.domains.referral_campaigns.validators import (
    CampaignForbiddenError,
    CampaignNotFoundError,
    CampaignStateError,
    CampaignValidationError,
    parse_decimal,
    parse_int,
    validate_campaign_payload,
    validate_code,
    validate_enum,
    validate_status_transition,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _sync_time_expiry(campaign: PromoCampaign, now: datetime | None = None) -> bool:
    """Transitions expired ACTIVE/PAUSED/DRAFT campaigns to EXPIRED if past valid_to."""
    check_now = now or _utcnow()
    if campaign.status in ('DRAFT', 'ACTIVE', 'PAUSED') and campaign.valid_to and check_now > campaign.valid_to:
        campaign.status = 'EXPIRED'
        return True
    return False


def _resolve_target_customer_id(
    raw_customer_id,
    actor_user_id: int,
    actor_role: str,
) -> int:
    role_upper = (actor_role or '').upper()
    if role_upper != 'ADMIN':
        if raw_customer_id is not None and str(raw_customer_id).strip() != '':
            requested = parse_int(raw_customer_id, 'customer_id', min_val=1)
            if requested != actor_user_id:
                raise CampaignForbiddenError("Customers can only validate or redeem coupons for their own account.")
        return actor_user_id

    if raw_customer_id is None or str(raw_customer_id).strip() == '':
        return actor_user_id
    target_id = parse_int(raw_customer_id, 'customer_id', min_val=1)
    user = db.session.get(User, target_id)
    if not user:
        raise CampaignNotFoundError(f"Customer user {target_id} not found.")
    return target_id


class ReferralCampaignService:
    """Service layer for promotional campaigns, coupon codes, redemptions, and analytics."""

    @staticmethod
    def sync_default_campaigns(actor_user_id: int | None = None) -> dict:
        """
        Idempotently seeds or refreshes campaigns from CustomerLoyaltyRewardsService.ACTIVE_COUPONS
        without duplicating static coupon definitions.
        """
        now = _utcnow()
        created_codes: list[str] = []
        updated_codes: list[str] = []

        for raw_code, coupon_info in CustomerLoyaltyRewardsService.ACTIVE_COUPONS.items():
            spec = build_campaign_spec_from_loyalty_coupon(raw_code, coupon_info)
            campaign = PromoCampaign.query.filter_by(campaign_code=spec['campaign_code']).first()

            if not campaign:
                campaign = PromoCampaign(
                    campaign_code=spec['campaign_code'],
                    name=spec['name'],
                    channel=spec['channel'],
                    discount_type=spec['discount_type'],
                    discount_value=spec['discount_value'],
                    max_discount_inr=spec['max_discount_inr'],
                    min_order_inr=spec['min_order_inr'],
                    allowed_cities_json=json.dumps(spec['allowed_cities']),
                    allowed_categories_json=json.dumps(spec['allowed_categories']),
                    total_budget_inr=spec['total_budget_inr'],
                    consumed_budget_inr=Decimal('0.00'),
                    max_global_uses=spec['max_global_uses'],
                    current_global_uses=0,
                    max_uses_per_customer=spec['max_uses_per_customer'],
                    valid_from=now - timedelta(days=1),
                    valid_to=now + timedelta(days=365),
                    status='ACTIVE',
                    created_by_user_id=actor_user_id,
                )
                db.session.add(campaign)
                db.session.flush()
                created_codes.append(spec['campaign_code'])
            else:
                campaign.name = spec['name']
                campaign.channel = spec['channel']
                campaign.discount_type = spec['discount_type']
                campaign.discount_value = spec['discount_value']
                campaign.max_discount_inr = spec['max_discount_inr']
                campaign.min_order_inr = spec['min_order_inr']
                if campaign.valid_to < now:
                    campaign.valid_to = now + timedelta(days=365)
                if campaign.status in ('DRAFT', 'EXPIRED') and not is_campaign_exhausted(campaign):
                    campaign.status = 'ACTIVE'
                updated_codes.append(spec['campaign_code'])

            coupon = CampaignCouponCode.query.filter_by(coupon_code=spec['coupon_code']).first()
            if not coupon:
                db.session.add(
                    CampaignCouponCode(
                        coupon_code=spec['coupon_code'],
                        campaign_id=campaign.id,
                        usage_count=0,
                        active=True,
                    )
                )
            elif coupon.campaign_id == campaign.id:
                coupon.active = True

        db.session.commit()
        campaigns = ReferralCampaignService.list_campaigns()
        return {
            'campaigns': campaigns,
            'count': len(campaigns),
            'created_campaign_codes': created_codes,
            'updated_campaign_codes': updated_codes,
            'source_coupon_count': len(CustomerLoyaltyRewardsService.ACTIVE_COUPONS),
        }

    @staticmethod
    def create_campaign(payload: dict, actor_user_id: int) -> dict:
        data = validate_campaign_payload(payload)

        if PromoCampaign.query.filter_by(campaign_code=data['campaign_code']).first():
            raise CampaignStateError(f"Campaign code '{data['campaign_code']}' already exists.")

        existing_coupons = CampaignCouponCode.query.filter(
            CampaignCouponCode.coupon_code.in_(data['coupon_codes'])
        ).all()
        if existing_coupons:
            dup_list = ', '.join(sorted(c.coupon_code for c in existing_coupons))
            raise CampaignStateError(f"Coupon code(s) already assigned: {dup_list}.")

        campaign = PromoCampaign(
            campaign_code=data['campaign_code'],
            name=data['name'],
            channel=data['channel'],
            discount_type=data['discount_type'],
            discount_value=data['discount_value'],
            max_discount_inr=data['max_discount_inr'],
            min_order_inr=data['min_order_inr'],
            allowed_cities_json=json.dumps(data['allowed_cities']),
            allowed_categories_json=json.dumps(data['allowed_categories']),
            total_budget_inr=data['total_budget_inr'],
            consumed_budget_inr=Decimal('0.00'),
            max_global_uses=data['max_global_uses'],
            current_global_uses=0,
            max_uses_per_customer=data['max_uses_per_customer'],
            valid_from=data['valid_from'],
            valid_to=data['valid_to'],
            status=data['status'],
            created_by_user_id=actor_user_id,
        )
        db.session.add(campaign)
        db.session.flush()

        for code in data['coupon_codes']:
            db.session.add(
                CampaignCouponCode(
                    coupon_code=code,
                    campaign_id=campaign.id,
                    usage_count=0,
                    active=True,
                )
            )

        db.session.commit()
        return campaign.to_dict()

    @staticmethod
    def add_coupon_code(campaign_id: int, payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise CampaignValidationError("JSON object required.")
        campaign = db.session.get(PromoCampaign, campaign_id)
        if not campaign:
            raise CampaignNotFoundError(f"Campaign {campaign_id} not found.")

        coupon_code = validate_code(payload.get('coupon_code'), 'coupon_code')
        if CampaignCouponCode.query.filter_by(coupon_code=coupon_code).first():
            raise CampaignStateError(f"Coupon code '{coupon_code}' already exists.")

        coupon = CampaignCouponCode(
            coupon_code=coupon_code,
            campaign_id=campaign.id,
            usage_count=0,
            active=bool(payload.get('active', True)),
        )
        db.session.add(coupon)
        db.session.commit()
        return coupon.to_dict()

    @staticmethod
    def list_campaigns(
        channel: str | None = None,
        status: str | None = None,
        search: str | None = None,
    ) -> list[dict]:
        query = PromoCampaign.query
        if channel:
            query = query.filter_by(channel=validate_enum(channel, CAMPAIGN_CHANNELS, 'channel'))
        if status:
            query = query.filter_by(status=validate_enum(status, CAMPAIGN_STATUSES, 'status'))

        rows = query.order_by(PromoCampaign.id.desc()).all()
        now = _utcnow()
        dirty = False
        for row in rows:
            if _sync_time_expiry(row, now=now):
                dirty = True
        if dirty:
            db.session.commit()

        if status:
            norm_status = validate_enum(status, CAMPAIGN_STATUSES, 'status')
            rows = [r for r in rows if r.status == norm_status]

        if search and str(search).strip():
            term = str(search).strip().lower()
            rows = [
                r
                for r in rows
                if term in r.campaign_code.lower()
                or term in r.name.lower()
                or any(term in c.coupon_code.lower() for c in r.coupons.all())
            ]

        return [r.to_dict() for r in rows]

    @staticmethod
    def get_campaign(campaign_id: int) -> dict:
        campaign = db.session.get(PromoCampaign, campaign_id)
        if not campaign:
            raise CampaignNotFoundError(f"Campaign {campaign_id} not found.")
        if _sync_time_expiry(campaign):
            db.session.commit()
        data = campaign.to_dict()
        logs = (
            PromoRedemptionLog.query.filter_by(campaign_id=campaign.id)
            .order_by(PromoRedemptionLog.id.desc())
            .limit(50)
            .all()
        )
        data['recent_redemptions'] = [log.to_dict() for log in logs]
        return data

    @staticmethod
    def update_campaign_status(campaign_id: int, payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise CampaignValidationError("JSON object required.")
        campaign = db.session.get(PromoCampaign, campaign_id)
        if not campaign:
            raise CampaignNotFoundError(f"Campaign {campaign_id} not found.")

        if _sync_time_expiry(campaign):
            db.session.commit()

        target = validate_status_transition(campaign.status, payload.get('status'))
        if target == 'ACTIVE':
            now = _utcnow()
            if campaign.valid_to and now > campaign.valid_to:
                raise CampaignStateError("Cannot activate campaign whose validity window has expired.")
            if is_campaign_exhausted(campaign):
                raise CampaignStateError("Cannot activate campaign with exhausted budget or global usage cap.")

        campaign.status = target
        db.session.commit()
        return campaign.to_dict()

    @staticmethod
    def _lookup_coupon_and_campaign(coupon_code_raw: str | None) -> tuple[CampaignCouponCode, PromoCampaign]:
        code = validate_code(coupon_code_raw, 'coupon_code')
        coupon = CampaignCouponCode.query.filter_by(coupon_code=code).first()
        if not coupon:
            raise CampaignNotFoundError(f"Coupon code '{code}' not found.")
        campaign = db.session.get(PromoCampaign, coupon.campaign_id)
        if not campaign:
            raise CampaignNotFoundError(f"Parent campaign for coupon '{code}' not found.")
        if _sync_time_expiry(campaign):
            db.session.commit()
        return coupon, campaign

    @staticmethod
    def validate_quote(
        payload: dict,
        actor_user_id: int,
        actor_role: str,
    ) -> dict:
        if not isinstance(payload, dict):
            raise CampaignValidationError("JSON object required.")

        customer_id = _resolve_target_customer_id(
            payload.get('customer_id'),
            actor_user_id=actor_user_id,
            actor_role=actor_role,
        )
        order_amount_inr = parse_decimal(payload.get('order_amount_inr'), 'order_amount_inr', min_val=Decimal('0.01'))
        coupon, campaign = ReferralCampaignService._lookup_coupon_and_campaign(payload.get('coupon_code'))

        customer_uses = PromoRedemptionLog.query.filter_by(
            campaign_id=campaign.id,
            customer_id=customer_id,
        ).count()

        quote = evaluate_campaign_quote(
            campaign=campaign,
            coupon=coupon,
            order_amount_inr=order_amount_inr,
            customer_uses_count=customer_uses,
            city=payload.get('city'),
            appliance_category=payload.get('appliance_category'),
        )

        return {
            'eligible': quote['eligible'],
            'reason_code': quote['reason_code'],
            'message': quote['message'],
            'coupon_code': coupon.coupon_code,
            'campaign_id': campaign.id,
            'campaign_code': campaign.campaign_code,
            'campaign_name': campaign.name,
            'channel': campaign.channel,
            'customer_id': customer_id,
            'customer_uses_so_far': customer_uses,
            'max_uses_per_customer': int(campaign.max_uses_per_customer or 0),
            'order_amount_inr': float(quote['order_amount_inr']),
            'discount_inr': float(quote['discount_inr']),
            'net_payable_inr': float(quote['net_payable_inr']),
            'budget_capped': quote['budget_capped'],
            'remaining_budget_inr': float(quote['remaining_budget_inr']),
            'remaining_global_uses': quote['remaining_global_uses'],
            'will_exhaust_campaign': quote['will_exhaust_campaign'],
        }

    @staticmethod
    def redeem_coupon(
        payload: dict,
        actor_user_id: int,
        actor_role: str,
    ) -> dict:
        if not isinstance(payload, dict):
            raise CampaignValidationError("JSON object required.")

        customer_id = _resolve_target_customer_id(
            payload.get('customer_id'),
            actor_user_id=actor_user_id,
            actor_role=actor_role,
        )
        order_amount_inr = parse_decimal(payload.get('order_amount_inr'), 'order_amount_inr', min_val=Decimal('0.01'))
        raw_booking_id = payload.get('booking_id')
        booking_id = (
            parse_int(raw_booking_id, 'booking_id', min_val=1)
            if raw_booking_id is not None and str(raw_booking_id).strip() != ''
            else None
        )
        city = str(payload.get('city') or '').strip() or None
        appliance_category = str(payload.get('appliance_category') or '').strip() or None

        coupon, campaign = ReferralCampaignService._lookup_coupon_and_campaign(payload.get('coupon_code'))

        if booking_id is not None:
            dup_booking = PromoRedemptionLog.query.filter_by(booking_id=booking_id).first()
            if dup_booking:
                raise CampaignStateError(
                    f"Booking {booking_id} already has a redeemed promo ({dup_booking.redemption_ref})."
                )

        customer_uses = PromoRedemptionLog.query.filter_by(
            campaign_id=campaign.id,
            customer_id=customer_id,
        ).count()

        quote = evaluate_campaign_quote(
            campaign=campaign,
            coupon=coupon,
            order_amount_inr=order_amount_inr,
            customer_uses_count=customer_uses,
            city=city,
            appliance_category=appliance_category,
        )

        if not quote['eligible']:
            if quote['reason_code'] in ('MIN_ORDER_NOT_MET', 'CITY_NOT_ELIGIBLE', 'CATEGORY_NOT_ELIGIBLE', 'INVALID_ORDER_AMOUNT'):
                raise CampaignValidationError(quote['message'])
            raise CampaignStateError(quote['message'])

        discount_applied = quote['discount_inr']
        redemption_ref = f"RED-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        log = PromoRedemptionLog(
            redemption_ref=redemption_ref,
            campaign_id=campaign.id,
            coupon_code=coupon.coupon_code,
            customer_id=customer_id,
            booking_id=booking_id,
            city=city,
            appliance_category=appliance_category,
            order_amount_inr=order_amount_inr,
            discount_applied_inr=discount_applied,
        )
        db.session.add(log)

        coupon.usage_count = int(coupon.usage_count or 0) + 1
        campaign.current_global_uses = int(campaign.current_global_uses or 0) + 1
        campaign.consumed_budget_inr = (
            Decimal(str(campaign.consumed_budget_inr or 0)) + discount_applied
        ).quantize(Decimal('0.01'))

        if is_campaign_exhausted(campaign):
            campaign.status = 'EXHAUSTED'

        db.session.commit()

        return {
            'redemption': log.to_dict(),
            'campaign': campaign.to_dict(),
            'quote': {
                'eligible': True,
                'reason_code': quote['reason_code'],
                'order_amount_inr': float(order_amount_inr),
                'discount_inr': float(discount_applied),
                'net_payable_inr': float(quote['net_payable_inr']),
                'budget_capped': quote['budget_capped'],
                'auto_exhausted': campaign.status == 'EXHAUSTED',
            },
        }

    @staticmethod
    def list_redemptions(
        actor_user_id: int,
        actor_role: str,
        campaign_id: int | None = None,
        customer_id: int | None = None,
    ) -> list[dict]:
        role_upper = (actor_role or '').upper()
        if role_upper != 'ADMIN':
            if customer_id is not None and customer_id != actor_user_id:
                raise CampaignForbiddenError("Customers can only inspect their own promo redemptions.")
            customer_id = actor_user_id

        query = PromoRedemptionLog.query
        if campaign_id is not None:
            query = query.filter_by(campaign_id=campaign_id)
        if customer_id is not None:
            query = query.filter_by(customer_id=customer_id)
        rows = query.order_by(PromoRedemptionLog.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_analytics(channel: str | None = None) -> dict:
        c_query = PromoCampaign.query
        if channel:
            norm_channel = validate_enum(channel, CAMPAIGN_CHANNELS, 'channel')
            c_query = c_query.filter_by(channel=norm_channel)
        campaigns = c_query.all()
        now = _utcnow()
        dirty = False
        for c in campaigns:
            if _sync_time_expiry(c, now=now):
                dirty = True
        if dirty:
            db.session.commit()

        campaign_ids = [c.id for c in campaigns]
        if campaign_ids:
            redemptions = (
                PromoRedemptionLog.query.filter(PromoRedemptionLog.campaign_id.in_(campaign_ids))
                .order_by(PromoRedemptionLog.id.desc())
                .all()
            )
        else:
            redemptions = []

        metrics = compute_campaign_analytics(campaigns, redemptions)
        metrics['recent_redemptions'] = [r.to_dict() for r in redemptions[:20]]
        return metrics

    @staticmethod
    def export_redemptions_csv(campaign_id: int | None = None) -> str:
        query = PromoRedemptionLog.query
        if campaign_id is not None:
            query = query.filter_by(campaign_id=campaign_id)
        rows = query.order_by(PromoRedemptionLog.id.desc()).all()

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            'redemption_ref',
            'campaign_code',
            'coupon_code',
            'customer_id',
            'booking_id',
            'city',
            'appliance_category',
            'order_amount_inr',
            'discount_applied_inr',
            'redeemed_at',
        ])
        for row in rows:
            writer.writerow([
                row.redemption_ref,
                row.campaign.campaign_code if row.campaign else '',
                row.coupon_code,
                row.customer_id,
                row.booking_id or '',
                row.city or '',
                row.appliance_category or '',
                f"{Decimal(str(row.order_amount_inr or 0)):.2f}",
                f"{Decimal(str(row.discount_applied_inr or 0)):.2f}",
                row.redeemed_at.isoformat() if row.redeemed_at else '',
            ])
        return buf.getvalue()
