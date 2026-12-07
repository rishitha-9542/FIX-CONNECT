"""
FIXCONNECT - Checklist Gatekeeper & Compliance Calculation
"""


def evaluate_execution_gate(
    *,
    total_steps: int,
    observations: list[dict],
    critical_step_ids: set[int],
) -> dict:
    observed_step_ids = {int(o['step_id']) for o in observations}
    failed_critical = any(
        (not bool(o['passed'])) and int(o['step_id']) in critical_step_ids
        for o in observations
    )
    all_completed = len(observed_step_ids) >= int(total_steps) and total_steps > 0
    if failed_critical:
        status = 'FAILED_SAFETY'
        safety_passed = False
    elif all_completed:
        status = 'AWAITING_SIGNOFF'
        safety_passed = True
    else:
        status = 'IN_PROGRESS'
        safety_passed = True

    return {
        'completed_steps': len(observed_step_ids),
        'safety_passed': safety_passed,
        'status': status,
    }
