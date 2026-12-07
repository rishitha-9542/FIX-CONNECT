"""
FIXCONNECT - Zone Expansion Feasibility Scoring & Validators
"""

VALID_TIERS = {'METRO', 'TIER_2', 'TIER_3'}


class ZoneExpansionError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def compute_feasibility_score(waitlist_signups: int, verified_techs: int, tier_class: str) -> float:
    demand_pts = min(50.0, float(waitlist_signups) * 0.5)
    supply_pts = min(40.0, float(verified_techs) * 8.0)
    tier_bonus = 10.0 if tier_class == 'METRO' else (7.0 if tier_class == 'TIER_2' else 4.0)
    return round(min(100.0, demand_pts + supply_pts + tier_bonus), 1)


def validate_pincode_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ZoneExpansionError("JSON body required", 400)
    pin = str(payload.get('pincode', '')).strip()
    city = str(payload.get('city_name', '')).strip()
    tier = str(payload.get('tier_class', 'TIER_2')).upper().strip()
    if len(pin) != 6 or not pin.isdigit() or len(city) < 2:
        raise ZoneExpansionError("6-digit numeric pincode and city_name are required", 400)
    if tier not in VALID_TIERS:
        raise ZoneExpansionError(f"Unsupported tier_class '{tier}'", 400)
    waitlist = max(0, int(payload.get('waitlist_signups', 0)))
    techs = max(0, int(payload.get('verified_tech_supply', 0)))
    return {
        'pincode': pin,
        'city_name': city[:64],
        'tier_class': tier,
        'waitlist_signups': waitlist,
        'verified_tech_supply': techs,
    }
