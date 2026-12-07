"""
FIXCONNECT - Partner Readiness & Stage Progression Engine
"""


def compute_readiness_score(
    *,
    verified_doc_types: set[str],
    bgv_clear: bool,
    experience_years: int,
    kit_dispatched: bool,
) -> float:
    """Weighted 0..100 score reflecting partner compliance & operational readiness."""
    score = 0.0
    if {'AADHAAR', 'PAN'}.issubset(verified_doc_types):
        score += 35.0
    elif verified_doc_types:
        score += 15.0
    if 'BANK_CANCELLED_CHEQUE' in verified_doc_types:
        score += 10.0
    if bgv_clear:
        score += 35.0
    score += min(10.0, float(experience_years) * 2.0)
    if kit_dispatched:
        score += 10.0
    return round(min(100.0, score), 1)
