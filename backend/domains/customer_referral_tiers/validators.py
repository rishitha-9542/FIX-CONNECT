"""
FIXCONNECT - Customer Referral Tiers Validators
"""


class ReferralTierError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_tier_config(payload: dict) -> dict:
    code = str(payload.get('tier_code', '')).upper().strip()
    title = str(payload.get('title', '')).strip()
    if not code or len(title) < 3:
        raise ReferralTierError("tier_code and title (>=3 chars) required", 400)
    min_refs = int(payload.get('min_verified_referrals', 0))
    ref_amt = float(payload.get('referrer_reward_inr', 150.0))
    ee_amt = float(payload.get('referee_reward_inr', 100.0))
    if min_refs < 0 or ref_amt <= 0 or ee_amt <= 0:
        raise ReferralTierError("Invalid referral threshold or reward values", 422)
    return {
        'tier_code': code[:32],
        'title': title[:80],
        'min_verified_referrals': min_refs,
        'referrer_reward_inr': round(ref_amt, 2),
        'referee_reward_inr': round(ee_amt, 2),
        'is_active': True,
    }
