"""
FIXCONNECT - Vehicle Compliance & EV Charging Tariff Calculator
"""

from datetime import date

EV_TARIFF_INR_PER_KWH = 8.5


def evaluate_vehicle_compliance(insurance_expiry_iso: str, puc_expiry_iso: str, as_of_iso: str | None = None) -> tuple[str, list[str]]:
    as_of = date.fromisoformat(as_of_iso) if as_of_iso else date.today()
    ins_dt = date.fromisoformat(insurance_expiry_iso)
    puc_dt = date.fromisoformat(puc_expiry_iso)

    breaches = []
    if ins_dt < as_of:
        breaches.append('INSURANCE_EXPIRED')
    if puc_dt < as_of:
        breaches.append('PUC_EXPIRED')

    if breaches:
        return 'GROUNDED', breaches

    min_days = min((ins_dt - as_of).days, (puc_dt - as_of).days)
    if min_days <= 15:
        return 'EXPIRING_SOON', ['RENEWAL_DUE_SOON']
    return 'COMPLIANT', []


def compute_ev_reimbursement(kwh_consumed: float) -> float:
    return round(max(0.0, float(kwh_consumed)) * EV_TARIFF_INR_PER_KWH, 2)
