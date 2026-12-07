"""
FIXCONNECT - Technician Rewards Business Service
"""

import uuid

from backend.domains.technician_rewards.models import (
    MilestoneBonusPayout,
    RewardMilestoneTier,
    TechnicianBadgeAward,
    TechnicianStreakRecord,
)
from backend.domains.technician_rewards.validators import (
    TechnicianRewardsError,
    qualifies_for_tier,
    validate_tier_payload,
)
from backend.extensions import db


class TechnicianRewardsService:

    @staticmethod
    def get_overview() -> dict:
        tiers = RewardMilestoneTier.query.order_by(RewardMilestoneTier.bonus_inr.desc()).all()
        badges = TechnicianBadgeAward.query.order_by(TechnicianBadgeAward.id.desc()).limit(50).all()
        payouts = MilestoneBonusPayout.query.order_by(MilestoneBonusPayout.id.desc()).limit(50).all()
        return {
            'kpis': {
                'active_tiers': sum(1 for t in tiers if t.is_active),
                'badges_awarded': len(badges),
                'eligible_payouts': sum(1 for p in payouts if p.status == 'ELIGIBLE'),
                'bonus_committed_inr': round(sum(float(p.bonus_inr) for p in payouts), 2),
            },
            'tiers': [t.to_dict() for t in tiers],
            'badges': [b.to_dict() for b in badges],
            'payouts': [p.to_dict() for p in payouts],
        }

    @staticmethod
    def create_tier(payload: dict) -> dict:
        data = validate_tier_payload(payload)
        code = data['tier_code'] or f"TIER-{uuid.uuid4().hex[:5].upper()}"
        if RewardMilestoneTier.query.filter_by(tier_code=code).first():
            raise TechnicianRewardsError(f"Tier '{code}' already exists", 409)
        tier = RewardMilestoneTier(
            tier_code=code,
            title=data['title'],
            min_monthly_jobs=data['min_monthly_jobs'],
            min_avg_rating=data['min_avg_rating'],
            max_rework_rate_pct=data['max_rework_rate_pct'],
            bonus_inr=data['bonus_inr'],
            is_active=True,
        )
        db.session.add(tier)
        db.session.commit()
        return tier.to_dict()

    @staticmethod
    def evaluate_monthly_milestone(technician_id: int, month_tag: str, completed_jobs: int, avg_rating: float, rework_rate_pct: float, streak_days: int = 0) -> dict:
        if technician_id <= 0 or len(str(month_tag or '')) != 7:
            raise TechnicianRewardsError("Positive technician_id and YYYY-MM month_tag required", 400)

        snap = TechnicianStreakRecord(
            streak_ref=f"STR-{uuid.uuid4().hex[:10].upper()}",
            technician_id=technician_id,
            month_tag=month_tag,
            completed_jobs=int(completed_jobs),
            avg_rating=round(float(avg_rating), 2),
            rework_rate_pct=round(float(rework_rate_pct), 2),
            streak_days=int(streak_days),
        )
        db.session.add(snap)

        tiers = RewardMilestoneTier.query.filter_by(is_active=True).order_by(RewardMilestoneTier.bonus_inr.desc()).all()
        matched_tier = next(
            (t for t in tiers if qualifies_for_tier(completed_jobs=completed_jobs, avg_rating=avg_rating, rework_rate_pct=rework_rate_pct, tier=t.to_dict())),
            None,
        )

        payout_dict = None
        if matched_tier:
            payout = MilestoneBonusPayout(
                payout_ref=f"MBP-{uuid.uuid4().hex[:10].upper()}",
                technician_id=technician_id,
                tier_id=matched_tier.id,
                month_tag=month_tag,
                bonus_inr=matched_tier.bonus_inr,
                status='ELIGIBLE',
            )
            db.session.add(payout)
            db.session.flush()
            payout_dict = payout.to_dict()

        badge_dict = None
        if streak_days >= 14 or rework_rate_pct == 0.0:
            badge = TechnicianBadgeAward(
                award_ref=f"BDG-{uuid.uuid4().hex[:10].upper()}",
                technician_id=technician_id,
                badge_code='ZERO_CALLBACK_PRO' if rework_rate_pct == 0.0 else 'STREAK_MASTER',
                badge_label='Zero-Callback Specialist' if rework_rate_pct == 0.0 else '14-Day Streak Master',
                points_awarded=250,
            )
            db.session.add(badge)
            db.session.flush()
            badge_dict = badge.to_dict()

        db.session.commit()
        return {'snapshot': snap.to_dict(), 'payout': payout_dict, 'badge': badge_dict}

    @staticmethod
    def approve_bonus(payout_id: int) -> dict:
        payout = db.session.get(MilestoneBonusPayout, payout_id)
        if not payout:
            raise TechnicianRewardsError("Milestone bonus payout not found", 404)
        payout.status = 'APPROVED'
        db.session.commit()
        return payout.to_dict()
