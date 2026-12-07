"""
FIXCONNECT - SRE Error-Budget Burn Rate & Circuit Breaker State Machine Engine
"""


def evaluate_error_budget(target_availability_pct: float, total_requests: int, failed_requests: int) -> dict:
    if total_requests <= 0:
        return {
            'observed_availability_pct': 100.0,
            'error_budget_remaining_pct': 100.0,
            'burn_rate': 0.0,
            'status': 'HEALTHY',
        }
    allowed_error_rate = max(1e-6, (100.0 - target_availability_pct) / 100.0)
    actual_error_rate = max(0.0, failed_requests / float(total_requests))
    burn_rate = round(actual_error_rate / allowed_error_rate, 3)
    consumed_pct = min(100.0, burn_rate * 100.0)
    remaining_pct = round(max(0.0, 100.0 - consumed_pct), 2)

    if burn_rate >= 1.0:
        status = 'BUDGET_EXHAUSTED'
    elif burn_rate >= 0.7:
        status = 'WARNING'
    else:
        status = 'HEALTHY'

    return {
        'observed_availability_pct': round((1.0 - actual_error_rate) * 100.0, 4),
        'error_budget_remaining_pct': remaining_pct,
        'burn_rate': burn_rate,
        'status': status,
    }


def advance_circuit_breaker(current_state: str, consecutive_failures: int, failure_threshold: int, outcome: str) -> tuple[str, int, bool]:
    """Transitions CLOSED -> OPEN on threshold failure, OPEN -> HALF_OPEN on probe, HALF_OPEN -> CLOSED on success."""
    outcome_up = outcome.upper()
    tripped_now = False
    if outcome_up == 'FAILURE':
        consecutive_failures += 1
        if current_state in {'CLOSED', 'HALF_OPEN'} and consecutive_failures >= failure_threshold:
            return 'OPEN', consecutive_failures, True
        return current_state, consecutive_failures, False

    if outcome_up == 'PROBE':
        return ('HALF_OPEN' if current_state == 'OPEN' else current_state), consecutive_failures, tripped_now

    # SUCCESS
    if current_state in {'HALF_OPEN', 'OPEN'}:
        return 'CLOSED', 0, False
    return 'CLOSED', 0, False
