"""
FIXCONNECT - Holiday Capacity Validators
"""


class HolidayCapacityError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_event_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise HolidayCapacityError("JSON body required", 400)
    name = str(payload.get('event_name', '')).strip()
    city = str(payload.get('city_code', '')).upper().strip()
    dt_str = str(payload.get('event_date', '')).strip()
    if len(name) < 3 or not city or len(dt_str) != 10:
        raise HolidayCapacityError("event_name, city_code, and YYYY-MM-DD event_date required", 400)
    try:
        factor = float(payload.get('demand_factor', 1.35))
        bonus = float(payload.get('overtime_bonus_inr', 250.0))
    except (TypeError, ValueError) as exc:
        raise HolidayCapacityError("demand_factor and overtime_bonus_inr must be numeric", 400) from exc
    if not (0.5 <= factor <= 3.0) or bonus < 0:
        raise HolidayCapacityError("Invalid demand_factor or negative bonus", 422)
    return {
        'event_code': str(payload.get('event_code', '')).upper().strip(),
        'event_name': name[:100],
        'city_code': city[:24],
        'event_date': dt_str,
        'demand_factor': round(factor, 2),
        'overtime_bonus_inr': round(bonus, 2),
        'is_blackout': bool(payload.get('is_blackout', False)),
    }
