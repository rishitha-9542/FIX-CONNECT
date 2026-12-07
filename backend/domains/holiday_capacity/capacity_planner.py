"""
FIXCONNECT - Holiday Standby Pool & Quota Allocation Calculator
"""


def compute_recommended_standby_count(max_bookings: int, demand_factor: float, confirmed_count: int) -> dict:
    """Estimate standby technicians required per 3 holiday slots."""
    needed_total = max(1, round((float(max_bookings) * float(demand_factor)) / 3.0))
    deficit = max(0, needed_total - int(confirmed_count))
    return {
        'recommended_technicians': needed_total,
        'confirmed_technicians': int(confirmed_count),
        'standby_deficit': deficit,
    }
