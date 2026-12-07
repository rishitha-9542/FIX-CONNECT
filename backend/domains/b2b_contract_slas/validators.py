"""
FIXCONNECT - B2B Contract SLAs Credit Calculator & Validators
"""


class B2bSlaError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def compute_sla_scorecard_and_credit(
    *,
    total_tickets: int,
    breached_tickets: int,
    uptime_target_pct: float,
    monthly_retainer_inr: float,
    penalty_pct_per_point: float,
) -> dict:
    total = max(1, int(total_tickets))
    breached = max(0, min(int(breached_tickets), total))
    achieved_pct = round(((total - breached) / total) * 100.0, 2)
    if achieved_pct >= float(uptime_target_pct):
        return {'achieved_uptime_pct': achieved_pct, 'sla_status': 'MET', 'credit_amount_inr': 0.0}
    shortfall_points = float(uptime_target_pct) - achieved_pct
    penalty_pct = min(25.0, shortfall_points * float(penalty_pct_per_point))
    credit = round(float(monthly_retainer_inr) * (penalty_pct / 100.0), 2)
    return {'achieved_uptime_pct': achieved_pct, 'sla_status': 'BREACHED', 'credit_amount_inr': credit}
