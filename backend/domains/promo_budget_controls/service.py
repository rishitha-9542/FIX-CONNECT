"""
FIXCONNECT - Promo Budget Controls Service
"""

import uuid
from datetime import datetime, timezone

from backend.domains.promo_budget_controls.models import (
    CircuitBreakerTrip,
    CouponLockRule,
    PromoBurnLedger,
    PromoCampaignCap,
)
from backend.domains.promo_budget_controls.validators import (
    PromoBudgetError,
    validate_campaign_payload,
)
from backend.extensions import db


class PromoBudgetService:
    @staticmethod
    def create_campaign(campaign_code, city_code, budget_limit_inr, min_roas_target=1.5):
        code, city = validate_campaign_payload(campaign_code, city_code, budget_limit_inr, min_roas_target)
        campaign = PromoCampaignCap(
            campaign_code=code[:40],
            city_code=city[:24],
            budget_limit_inr=budget_limit_inr,
            spent_inr=0.0,
            min_roas_target=min_roas_target,
            status='ACTIVE',
        )
        db.session.add(campaign)
        db.session.flush()

        lock_rule = CouponLockRule(
            campaign_id=campaign.id,
            coupon_code=code[:40],
            is_locked=False,
        )
        db.session.add(lock_rule)
        db.session.commit()
        return {'campaign': campaign.to_dict(), 'coupon_lock': lock_rule.to_dict()}

    @staticmethod
    def record_redemption(campaign_id, booking_ref, discount_inr, revenue_attributed_inr):
        campaign = db.session.get(PromoCampaignCap, campaign_id)
        if not campaign:
            raise PromoBudgetError('Promo campaign not found', status_code=404)
        lock_rule = CouponLockRule.query.filter_by(campaign_id=campaign.id).first()
        if campaign.status != 'ACTIVE' or (lock_rule and lock_rule.is_locked):
            raise PromoBudgetError('Promo coupon is locked due to budget/RoAS circuit breaker', status_code=409)
        if discount_inr <= 0 or revenue_attributed_inr < 0 or not (booking_ref or '').strip():
            raise PromoBudgetError('Valid booking reference, positive discount, and non-negative revenue required')

        campaign.spent_inr = round(campaign.spent_inr + discount_inr, 2)
        campaign.updated_at = datetime.now(timezone.utc)
        ledger = PromoBurnLedger(
            burn_ref=f'PBL-{uuid.uuid4().hex[:8].upper()}',
            campaign_id=campaign.id,
            booking_ref=booking_ref.strip()[:48],
            discount_inr=discount_inr,
            revenue_attributed_inr=revenue_attributed_inr,
        )
        db.session.add(ledger)
        db.session.flush()

        rows = PromoBurnLedger.query.filter_by(campaign_id=campaign.id).all()
        total_rev = sum(r.revenue_attributed_inr for r in rows)
        total_disc = sum(r.discount_inr for r in rows)
        roas = (total_rev / total_disc) if total_disc > 0 else campaign.min_roas_target

        trip = None
        if campaign.spent_inr >= campaign.budget_limit_inr or roas < campaign.min_roas_target:
            campaign.status = 'PAUSED_CAP'
            if lock_rule:
                lock_rule.is_locked = True
                lock_rule.updated_at = datetime.now(timezone.utc)
            trip = CircuitBreakerTrip(
                trip_ref=f'CBT-{uuid.uuid4().hex[:8].upper()}',
                campaign_id=campaign.id,
                reason=f'Spend {campaign.spent_inr}/{campaign.budget_limit_inr}, RoAS {round(roas, 2)} < {campaign.min_roas_target}',
            )
            db.session.add(trip)

        db.session.commit()
        return {
            'campaign': campaign.to_dict(),
            'ledger': ledger.to_dict(),
            'coupon_lock': lock_rule.to_dict() if lock_rule else None,
            'trip': trip.to_dict() if trip else None,
        }

    @staticmethod
    def get_overview():
        campaigns = PromoCampaignCap.query.order_by(PromoCampaignCap.id.desc()).all()
        trips = CircuitBreakerTrip.query.order_by(CircuitBreakerTrip.id.desc()).limit(50).all()
        locks = CouponLockRule.query.order_by(CouponLockRule.id.desc()).all()
        return {
            'campaigns': [c.to_dict() for c in campaigns],
            'trips': [t.to_dict() for t in trips],
            'coupon_locks': [l.to_dict() for l in locks],
        }
