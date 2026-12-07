"""
FIXCONNECT - Skill Certification Scoring, Expiry & Eligibility Gate Engine
"""

from datetime import date, datetime


def compute_composite_assessment(safety: int, diagnostics: int, comms: int, min_pass: int = 80) -> tuple[float, bool]:
    # Safety weighted 45%, diagnostics 35%, customer communication 20%
    composite = round(safety * 0.45 + diagnostics * 0.35 + comms * 0.20, 1)
    passed = composite >= float(min_pass) and safety >= 75
    return composite, passed


def evaluate_license_status(expires_date_iso: str, current_status: str, as_of: date | None = None) -> str:
    if current_status == 'REVOKED':
        return 'REVOKED'
    today = as_of or date.today()
    exp = datetime.strptime(expires_date_iso, '%Y-%m-%d').date()
    days_left = (exp - today).days
    if days_left < 0:
        return 'EXPIRED'
    if days_left <= 30:
        return 'EXPIRING_SOON'
    return 'ACTIVE'
