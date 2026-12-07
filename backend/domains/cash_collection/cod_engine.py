"""
FIXCONNECT - COD Float Cap & Remittance Variance Engine
"""

SHORTFALL_TOLERANCE_INR = 1.0


def evaluate_deposit_reconciliation(expected_inr: float, deposited_inr: float) -> dict:
    exp = round(float(expected_inr), 2)
    dep = round(float(deposited_inr), 2)
    variance = round(dep - exp, 2)
    shortfall = round(max(0.0, exp - dep), 2)
    verified_status = 'VERIFIED' if abs(variance) <= SHORTFALL_TOLERANCE_INR else 'DISCREPANCY'
    return {
        'expected_inr': exp,
        'deposited_inr': dep,
        'variance_inr': variance,
        'shortfall_inr': shortfall,
        'verified_status': verified_status,
    }
