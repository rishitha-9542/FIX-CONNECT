"""
FIXCONNECT - Real-Time Fraud Risk Scoring & Velocity Engine
"""


def compute_composite_risk_score(
    *,
    events_in_window: int,
    max_events_per_hour: int,
    rule_weight: float,
    device_blocked: bool = False,
    prior_confirmed_flags: int = 0,
) -> dict:
    """Compute bounded [0..100] risk score and recommended enforcement decision."""
    ratio = float(events_in_window) / max(1.0, float(max_events_per_hour))
    velocity_component = min(65.0, round(ratio * float(rule_weight), 2)) if events_in_window > max_events_per_hour else round(ratio * 10.0, 2)
    device_penalty = 35.0 if device_blocked else 0.0
    history_penalty = min(30.0, prior_confirmed_flags * 15.0)

    total_score = round(min(100.0, velocity_component + device_penalty + history_penalty), 2)
    if total_score >= 75.0 or device_blocked:
        tier = 'CRITICAL'
        decision = 'AUTO_HOLD'
    elif total_score >= 45.0:
        tier = 'ELEVATED'
        decision = 'CHALLENGE'
    else:
        tier = 'LOW'
        decision = 'ALLOW'

    return {
        'risk_score': total_score,
        'risk_tier': tier,
        'decision': decision,
        'velocity_breached': events_in_window > max_events_per_hour,
    }
