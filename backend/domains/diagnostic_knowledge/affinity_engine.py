"""
FIXCONNECT - Bayesian Posterior Affinity Scorer for Technician Spare Recommendations
"""


def compute_posterior_affinity(prior: float, matched_outcomes: int, total_outcomes: int) -> float:
    """Beta-prior smoothed affinity score in [0.05, 0.99]."""
    alpha = float(prior) * 4.0 + float(matched_outcomes)
    beta = (1.0 - float(prior)) * 4.0 + max(0, int(total_outcomes) - int(matched_outcomes))
    return round(max(0.05, min(0.99, alpha / max(alpha + beta, 1e-6))), 3)
