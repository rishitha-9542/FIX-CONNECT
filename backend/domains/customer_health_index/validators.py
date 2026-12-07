"""
FIXCONNECT - Customer Health Index Validators
"""


class CustomerHealthError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def score_customer_health(customer_id, cancellations_90d, nps_rating, delayed_visits=0):
    if not customer_id or customer_id < 1:
        raise CustomerHealthError('Valid customer_id is required')
    if cancellations_90d < 0 or delayed_visits < 0:
        raise CustomerHealthError('Counts cannot be negative')
    if nps_rating < 0 or nps_rating > 10:
        raise CustomerHealthError('NPS rating must be between 0 and 10')

    score = 100 - (cancellations_90d * 18) - (delayed_visits * 10)
    if nps_rating <= 5:
        score -= (6 - nps_rating) * 7
    score = max(0, min(100, score))

    if score < 50:
        tier = 'HIGH_RISK'
    elif score < 75:
        tier = 'WATCH'
    else:
        tier = 'HEALTHY'
    return score, tier
