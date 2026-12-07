"""
FIXCONNECT - Promo Budget Controls Validators
"""


class PromoBudgetError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_campaign_payload(campaign_code, city_code, budget_limit_inr, min_roas_target):
    code = (campaign_code or '').strip().upper()
    city = (city_code or '').strip().upper()
    if len(code) < 3 or not city:
        raise PromoBudgetError('Campaign code and city code are required')
    if budget_limit_inr <= 0 or min_roas_target <= 0:
        raise PromoBudgetError('Budget limit and min RoAS must be positive')
    return code, city
