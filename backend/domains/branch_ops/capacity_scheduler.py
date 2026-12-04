"""
FIXCONNECT - Branch Bay Capacity Scheduler & Geospatial Routing
Manages daily slot bay windows, atomic reservation/release/blocking with
overbooking prevention, 7-day utilization forecasts, and Haversine nearest-branch lookup.
"""

from datetime import date, datetime, timedelta
import math
from typing import Optional

from backend.extensions import db
from backend.domains.branch_ops.models import BranchCapacityWindow, ServiceBranch
from backend.domains.branch_ops.validators import (
    BranchConflictError,
    BranchStateError,
    BranchValidationError,
    validate_geo_coordinates,
    validate_pincode,
    validate_slot_name,
    validate_window_date,
)

SLOTS_ORDER = ('MORNING', 'AFTERNOON', 'EVENING')
EARTH_RADIUS_KM = 6371.0


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates great-circle Haversine distance in kilometers between two coordinates."""
    phi1 = math.radians(float(lat1))
    phi2 = math.radians(float(lat2))
    d_phi = math.radians(float(lat2) - float(lat1))
    d_lam = math.radians(float(lon2) - float(lon1))

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * (math.sin(d_lam / 2.0) ** 2)
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return round(EARTH_RADIUS_KM * c, 2)


def _require_branch(branch_id: int) -> ServiceBranch:
    branch = db.session.get(ServiceBranch, branch_id)
    if not branch:
        raise LookupError(f"ServiceBranch {branch_id} not found.")
    return branch


def _default_slot_bays(branch: ServiceBranch) -> int:
    daily = max(1, int(branch.daily_bay_capacity or 3))
    return max(1, math.ceil(daily / len(SLOTS_ORDER)))


def upsert_capacity_window(
    branch_id: int,
    window_date: str,
    slot_name: str,
    total_bays: int,
    blocked_bays: int = 0,
    hold_reason: Optional[str] = None,
) -> BranchCapacityWindow:
    """Creates or updates a branch capacity window while guaranteeing reserved + blocked <= total."""
    branch = _require_branch(branch_id)
    if branch.status == 'CLOSED':
        raise BranchStateError("Cannot configure capacity on a CLOSED branch.")

    clean_date = validate_window_date(window_date)
    clean_slot = validate_slot_name(slot_name)

    try:
        total = int(total_bays)
        blocked = int(blocked_bays or 0)
    except (TypeError, ValueError):
        raise BranchValidationError("total_bays and blocked_bays must be integers.")

    if total < 0 or blocked < 0:
        raise BranchValidationError("total_bays and blocked_bays cannot be negative.")

    window = BranchCapacityWindow.query.filter_by(
        branch_id=branch_id,
        window_date=clean_date,
        slot_name=clean_slot,
    ).first()

    reserved = int(window.reserved_bays) if window else 0
    if reserved + blocked > total:
        raise BranchConflictError(
            f"Capacity conflict: reserved ({reserved}) + blocked ({blocked}) exceeds total_bays ({total})."
        )

    if window is None:
        window = BranchCapacityWindow(
            branch_id=branch_id,
            window_date=clean_date,
            slot_name=clean_slot,
            total_bays=total,
            reserved_bays=0,
            blocked_bays=blocked,
            hold_reason=hold_reason.strip() if hold_reason else None,
        )
        db.session.add(window)
    else:
        window.total_bays = total
        window.blocked_bays = blocked
        window.hold_reason = hold_reason.strip() if hold_reason else None
        window.updated_at = datetime.utcnow()

    db.session.commit()
    return window


def reserve_bays(
    branch_id: int,
    window_date: str,
    slot_name: str,
    bays: int = 1,
) -> BranchCapacityWindow:
    """Atomically reserves bay capacity on an ACTIVE branch without overbooking."""
    branch = _require_branch(branch_id)
    if branch.status != 'ACTIVE':
        raise BranchStateError(f"Branch '{branch.branch_code}' must be ACTIVE to reserve bays (current: {branch.status}).")

    clean_date = validate_window_date(window_date)
    clean_slot = validate_slot_name(slot_name)

    try:
        qty = int(bays)
    except (TypeError, ValueError):
        raise BranchValidationError("bays must be a positive integer.")
    if qty < 1:
        raise BranchValidationError("bays to reserve must be at least 1.")

    window = BranchCapacityWindow.query.filter_by(
        branch_id=branch_id,
        window_date=clean_date,
        slot_name=clean_slot,
    ).first()

    if window is None:
        window = BranchCapacityWindow(
            branch_id=branch_id,
            window_date=clean_date,
            slot_name=clean_slot,
            total_bays=_default_slot_bays(branch),
            reserved_bays=0,
            blocked_bays=0,
        )
        db.session.add(window)
        db.session.flush()

    available = int(window.total_bays) - int(window.reserved_bays) - int(window.blocked_bays)
    if qty > available:
        raise BranchConflictError(
            f"Overbooking prevented on {branch.branch_code} ({clean_date} {clean_slot}): "
            f"requested {qty} bays, only {max(0, available)} available."
        )

    # Atomic guarded UPDATE prevents concurrent race overbooking at SQL level as well
    updated = (
        BranchCapacityWindow.query.filter(
            BranchCapacityWindow.id == window.id,
            (BranchCapacityWindow.reserved_bays + BranchCapacityWindow.blocked_bays + qty)
            <= BranchCapacityWindow.total_bays,
        )
        .update(
            {
                BranchCapacityWindow.reserved_bays: BranchCapacityWindow.reserved_bays + qty,
                BranchCapacityWindow.updated_at: datetime.utcnow(),
            },
            synchronize_session=False,
        )
    )
    if updated == 0:
        db.session.rollback()
        raise BranchConflictError(
            f"Concurrent bay reservation conflict on {branch.branch_code} ({clean_date} {clean_slot})."
        )

    db.session.commit()
    db.session.refresh(window)
    return window


def release_bays(
    branch_id: int,
    window_date: str,
    slot_name: str,
    bays: int = 1,
) -> BranchCapacityWindow:
    """Releases previously reserved bays for a branch slot."""
    _require_branch(branch_id)
    clean_date = validate_window_date(window_date)
    clean_slot = validate_slot_name(slot_name)

    try:
        qty = int(bays)
    except (TypeError, ValueError):
        raise BranchValidationError("bays must be a positive integer.")
    if qty < 1:
        raise BranchValidationError("bays to release must be at least 1.")

    window = BranchCapacityWindow.query.filter_by(
        branch_id=branch_id,
        window_date=clean_date,
        slot_name=clean_slot,
    ).first()
    if window is None:
        raise LookupError(f"No capacity window found for branch {branch_id} on {clean_date} {clean_slot}.")

    window.reserved_bays = max(0, int(window.reserved_bays) - qty)
    window.updated_at = datetime.utcnow()
    db.session.commit()
    return window


def get_7day_utilization_forecast(branch_id: int, start_date: Optional[str] = None) -> dict:
    """Computes a 7-day slot-by-slot bay utilization forecast for a branch."""
    branch = _require_branch(branch_id)
    if start_date:
        clean_start = validate_window_date(start_date)
        base_day = datetime.strptime(clean_start, '%Y-%m-%d').date()
    else:
        base_day = date.today()

    days = [(base_day + timedelta(days=offset)).isoformat() for offset in range(7)]
    windows = BranchCapacityWindow.query.filter(
        BranchCapacityWindow.branch_id == branch_id,
        BranchCapacityWindow.window_date.in_(days),
    ).all()
    window_map = {(w.window_date, w.slot_name): w for w in windows}
    default_bays = _default_slot_bays(branch)

    daily_forecast = []
    grand_total = 0
    grand_reserved = 0
    grand_blocked = 0

    for day_str in days:
        slots = []
        day_total = 0
        day_reserved = 0
        day_blocked = 0

        for slot in SLOTS_ORDER:
            w = window_map.get((day_str, slot))
            if w is not None:
                total = int(w.total_bays)
                reserved = int(w.reserved_bays)
                blocked = int(w.blocked_bays)
                hold_reason = w.hold_reason
                configured = True
            else:
                total = default_bays
                reserved = 0
                blocked = 0
                hold_reason = None
                configured = False

            available = max(0, total - reserved - blocked)
            util = round((reserved / total) * 100.0, 2) if total > 0 else 0.0
            slots.append({
                'slot_name': slot,
                'total_bays': total,
                'reserved_bays': reserved,
                'blocked_bays': blocked,
                'available_bays': available,
                'utilization_pct': util,
                'hold_reason': hold_reason,
                'explicitly_configured': configured,
            })
            day_total += total
            day_reserved += reserved
            day_blocked += blocked

        day_available = max(0, day_total - day_reserved - day_blocked)
        day_util = round((day_reserved / day_total) * 100.0, 2) if day_total > 0 else 0.0
        daily_forecast.append({
            'window_date': day_str,
            'total_bays': day_total,
            'reserved_bays': day_reserved,
            'blocked_bays': day_blocked,
            'available_bays': day_available,
            'utilization_pct': day_util,
            'slots': slots,
        })
        grand_total += day_total
        grand_reserved += day_reserved
        grand_blocked += day_blocked

    overall_util = round((grand_reserved / grand_total) * 100.0, 2) if grand_total > 0 else 0.0
    return {
        'branch_id': branch.id,
        'branch_code': branch.branch_code,
        'start_date': days[0],
        'end_date': days[-1],
        'total_bays': grand_total,
        'reserved_bays': grand_reserved,
        'blocked_bays': grand_blocked,
        'available_bays': max(0, grand_total - grand_reserved - grand_blocked),
        'utilization_pct': overall_util,
        'days': daily_forecast,
    }


def find_nearest_active_branches(
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    pincode: Optional[str] = None,
    limit: int = 5,
) -> list[dict]:
    """
    Routes customer location (lat/lon and/or 6-digit PIN) to the nearest ACTIVE branches.
    Computes Haversine distance when coordinates are supplied; prioritizes exact PIN
    and postal sorting district matches when routing by PIN code.
    """
    has_coords = lat is not None and lon is not None and str(lat).strip() != '' and str(lon).strip() != ''
    clean_pin = validate_pincode(pincode) if (pincode is not None and str(pincode).strip() != '') else None

    if not has_coords and not clean_pin:
        raise BranchValidationError("Provide either lat/lon coordinates or a valid 6-digit pincode.")

    target_lat = None
    target_lon = None
    if has_coords:
        dec_lat, dec_lon = validate_geo_coordinates(lat, lon)
        target_lat = float(dec_lat)
        target_lon = float(dec_lon)

    try:
        top_n = max(1, min(50, int(limit or 5)))
    except (TypeError, ValueError):
        top_n = 5

    active_branches = ServiceBranch.query.filter_by(status='ACTIVE').all()
    ranked = []

    for branch in active_branches:
        item = branch.to_dict(public_view=True)
        pin_exact = bool(clean_pin and branch.pincode == clean_pin)
        pin_prefix_match = bool(clean_pin and branch.pincode[:3] == clean_pin[:3])

        if target_lat is not None and target_lon is not None:
            dist_km = haversine_distance_km(
                target_lat,
                target_lon,
                float(branch.latitude),
                float(branch.longitude),
            )
            within_radius = dist_km <= float(branch.service_radius_km or 15.0)
            sort_key = (0 if within_radius else 1, dist_km, 0 if pin_exact else 1)
        else:
            dist_km = None
            within_radius = pin_exact or pin_prefix_match
            sort_key = (
                0 if pin_exact else (1 if pin_prefix_match else 2),
                abs(int(branch.pincode) - int(clean_pin)),
                branch.branch_code,
            )

        item['distance_km'] = dist_km
        item['within_service_radius'] = within_radius
        item['pincode_exact_match'] = pin_exact
        ranked.append((sort_key, item))

    ranked.sort(key=lambda pair: pair[0])
    return [entry[1] for entry in ranked[:top_n]]
