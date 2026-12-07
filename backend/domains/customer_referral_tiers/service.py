"""
FIXCONNECT - Customer Referral Tiers Business Service
"""

import uuid

from backend.domains.customer_referral_tiers.models import (
    AmbassadorTierConfig,
    CustomerReferralCode,
    ReferralAttributionEvent,
    ReferralRewardCredit,
)
from backend.domains.customer_referral_tiers.validators import ReferralTierError, validate_tier_config
from backend.extensions import db


class CustomerReferralTierService:

    @staticmethod
    def get_overview() -> dict:
        tiers = AmbassadorTierConfig.query.order_by(AmbassadorTierConfig.min_verified_referrals.asc()).all()
        links = CustomerReferralCode.query.order_by(CustomerReferralCode.verified_count.desc()).limit(50).all()
        attrs = ReferralAttributionEvent.query.order_by(ReferralAttributionEvent.id.desc()).limit(50).all()
        rewards = ReferralRewardCredit.query.order_by(ReferralRewardCredit.id.desc()).limit(50).all()
        return {
            'kpis': {
                'active_tiers': sum(1 for t in tiers if t.is_active),
                'referral_links': len(links),
                'verified_referrals': sum(1 for a in attrs if a.status == 'VERIFIED'),
                'blocked_fraud_invites': sum(1 for a in attrs if a.status == 'BLOCKED_FRAUD'),
                'rewards_disbursed_inr': round(sum(float(r.amount_inr) for r in rewards), 2),
            },
            'tiers': [t.to_dict() for t in tiers],
            'links': [l.to_dict() for l in links],
            'attributions': [a.to_dict() for a in attrs],
        }

    @staticmethod
    def create_tier(payload: dict) -> dict:
        data = validate_tier_config(payload)
        if AmbassadorTierConfig.query.filter_by(tier_code=data['tier_code']).first():
            raise ReferralTierError(f"Tier '{data['tier_code']}' already exists", 409)
        tier = AmbassadorTierConfig(**data)
        db.session.add(tier)
        db.session.commit()
        return tier.to_dict()

    @staticmethod
    def generate_customer_link(customer_id: int) -> dict:
        if customer_id <= 0:
            raise ReferralTierError("Positive customer_id required", 400)
        existing = CustomerReferralCode.query.filter_by(referrer_customer_id=customer_id).first()
        if existing:
            return existing.to_dict()
        link = CustomerReferralCode(
            referral_code=f"FIX-{customer_id}-{uuid.uuid4().hex[:5].upper()}",
            referrer_customer_id=customer_id,
            tier_code='BRONZE',
            verified_count=0,
            total_earned_inr=0.0,
        )
        db.session.add(link)
        db.session.commit()
        return link.to_dict()

    @staticmethod
    def claim_invite(referral_code: str, referee_customer_id: int, device_hash: str) -> dict:
        link = CustomerReferralCode.query.filter_by(referral_code=str(referral_code).upper().strip()).first()
        if not link:
            raise ReferralTierError("Referral code not found", 404)
        if referee_customer_id <= 0 or referee_customer_id == link.referrer_customer_id:
            raise ReferralTierError("Self-referral is prohibited", 422)
        if ReferralAttributionEvent.query.filter_by(referee_customer_id=referee_customer_id).first():
            raise ReferralTierError("Referee customer already attributed", 409)

        dhash = str(device_hash or '').strip()[:64] or 'UNKNOWN'
        duplicate_device = ReferralAttributionEvent.query.filter_by(referral_code_id=link.id, device_hash=dhash).first()
        status = 'BLOCKED_FRAUD' if duplicate_device else 'PENDING_FIRST_JOB'
        attr = ReferralAttributionEvent(
            attr_ref=f"ATR-{uuid.uuid4().hex[:10].upper()}",
            referral_code_id=link.id,
            referee_customer_id=referee_customer_id,
            device_hash=dhash,
            status=status,
        )
        db.session.add(attr)
        db.session.commit()
        return attr.to_dict()

    @staticmethod
    def settle_first_job(attribution_id: int) -> dict:
        attr = db.session.get(ReferralAttributionEvent, attribution_id)
        if not attr:
            raise ReferralTierError("Attribution not found", 404)
        if attr.status != 'PENDING_FIRST_JOB':
            raise ReferralTierError(f"Cannot settle attribution in status '{attr.status}'", 422)
        link = db.session.get(CustomerReferralCode, attr.referral_code_id)
        link.verified_count += 1

        tiers = AmbassadorTierConfig.query.filter_by(is_active=True).order_by(AmbassadorTierConfig.min_verified_referrals.desc()).all()
        matched = next((t for t in tiers if link.verified_count >= t.min_verified_referrals), None)
        ref_amt = matched.referrer_reward_inr if matched else 150.0
        ee_amt = matched.referee_reward_inr if matched else 100.0
        if matched:
            link.tier_code = matched.tier_code

        attr.status = 'VERIFIED'
        link.total_earned_inr = round(float(link.total_earned_inr) + float(ref_amt), 2)

        r1 = ReferralRewardCredit(
            reward_ref=f"RWD-{uuid.uuid4().hex[:10].upper()}",
            attribution_id=attr.id,
            beneficiary_customer_id=link.referrer_customer_id,
            role_side='REFERRER',
            amount_inr=ref_amt,
        )
        r2 = ReferralRewardCredit(
            reward_ref=f"RWD-{uuid.uuid4().hex[:10].upper()}",
            attribution_id=attr.id,
            beneficiary_customer_id=attr.referee_customer_id,
            role_side='REFEREE',
            amount_inr=ee_amt,
        )
        db.session.add(r1)
        db.session.add(r2)
        db.session.commit()
        return {'attribution': attr.to_dict(), 'link': link.to_dict(), 'credits': [r1.to_dict(), r2.to_dict()]}
