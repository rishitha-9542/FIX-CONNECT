"""
FIXCONNECT - Technician Rewards Validators & Tier Evaluator
"""


class TechnicianRewardsError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_tier_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise TechnicianRewardsError("JSON body required", 400)
    title = str(payload.get('title', '')).strip()
    if len(title) < 3:
        raise TechnicianRewardsError("title (>=3 chars) required", 400)
    try:
        jobs = int(payload.get('min_monthly_jobs', 20))
        rating = float(payload.get('min_avg_rating', 4.5))
        rework = float(payload.get('max_rework_rate_pct', 3.0))
        bonus = float(payload.get('bonus_inr', 1500.0))
    except (TypeError, ValueError) as exc:
        raise TechnicianRewardsError("Numeric tier thresholds required", 400) from exc
    if jobs <= 0 or not (1.0 <= rating <= 5.0) or bonus <= 0:
        raise TechnicianRewardsError("Tier thresholds out of range", 422)
    return {
        'tier_code': str(payload.get('tier_code', '')).upper().strip(),
        'title': title[:80],
        'min_monthly_jobs': jobs,
        'min_avg_rating': round(rating, 2),
        'max_rework_rate_pct': round(rework, 2),
        'bonus_inr': round(bonus, 2),
    }


def qualifies_for_tier(*, completed_jobs: int, avg_rating: float, rework_rate_pct: float, tier: dict) -> bool:
    return (
        completed_jobs >= int(tier['min_monthly_jobs'])
        and avg_rating >= float(tier['min_avg_rating'])
        and rework_rate_pct <= float(tier['max_rework_rate_pct'])
    )
