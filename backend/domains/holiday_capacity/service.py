"""
FIXCONNECT - Holiday Capacity Business Service
"""

import uuid

from backend.domains.holiday_capacity.capacity_planner import compute_recommended_standby_count
from backend.domains.holiday_capacity.models import (
    HolidayCalendarEvent,
    HolidayCapacityReservation,
    StandbyRosterSlot,
    ZoneCapacityQuota,
)
from backend.domains.holiday_capacity.validators import HolidayCapacityError, validate_event_payload
from backend.extensions import db


class HolidayCapacityService:

    @staticmethod
    def get_overview() -> dict:
        events = HolidayCalendarEvent.query.order_by(HolidayCalendarEvent.event_date.asc()).all()
        quotas = ZoneCapacityQuota.query.order_by(ZoneCapacityQuota.id.desc()).limit(50).all()
        rosters = StandbyRosterSlot.query.order_by(StandbyRosterSlot.id.desc()).limit(50).all()
        return {
            'kpis': {
                'holiday_events': len(events),
                'blackout_events': sum(1 for e in events if e.is_blackout),
                'confirmed_standby_techs': sum(1 for r in rosters if r.status == 'CONFIRMED'),
                'booked_holiday_slots': sum(q.booked_count for q in quotas),
            },
            'events': [e.to_dict() for e in events],
            'quotas': [q.to_dict() for q in quotas],
            'rosters': [r.to_dict() for r in rosters],
        }

    @staticmethod
    def create_event(payload: dict) -> dict:
        data = validate_event_payload(payload)
        code = data['event_code'] or f"HOL-{data['city_code'][:3]}-{uuid.uuid4().hex[:5].upper()}"
        if HolidayCalendarEvent.query.filter_by(event_code=code).first():
            raise HolidayCapacityError(f"Event code '{code}' already exists", 409)
        evt = HolidayCalendarEvent(
            event_code=code,
            event_name=data['event_name'],
            city_code=data['city_code'],
            event_date=data['event_date'],
            demand_factor=data['demand_factor'],
            overtime_bonus_inr=data['overtime_bonus_inr'],
            is_blackout=data['is_blackout'],
        )
        db.session.add(evt)
        db.session.commit()
        return evt.to_dict()

    @staticmethod
    def set_zone_quota(event_id: int, zone_code: str, max_bookings: int, blackout_active: bool = False) -> dict:
        evt = db.session.get(HolidayCalendarEvent, event_id)
        if not evt:
            raise HolidayCapacityError("Holiday event not found", 404)
        if max_bookings < 0 or not str(zone_code or '').strip():
            raise HolidayCapacityError("Valid zone_code and non-negative max_bookings required", 400)
        quota = ZoneCapacityQuota(
            quota_ref=f"ZQ-{uuid.uuid4().hex[:8].upper()}",
            event_id=evt.id,
            zone_code=str(zone_code).upper().strip()[:32],
            max_bookings=int(max_bookings),
            booked_count=0,
            blackout_active=bool(blackout_active or evt.is_blackout),
        )
        db.session.add(quota)
        db.session.commit()
        return quota.to_dict()

    @staticmethod
    def confirm_standby(event_id: int, technician_id: int, zone_code: str, shift_window: str = '09:00-18:00') -> dict:
        evt = db.session.get(HolidayCalendarEvent, event_id)
        if not evt:
            raise HolidayCapacityError("Holiday event not found", 404)
        if technician_id <= 0 or not str(zone_code or '').strip():
            raise HolidayCapacityError("technician_id and zone_code required", 400)
        slot = StandbyRosterSlot(
            roster_ref=f"STB-{uuid.uuid4().hex[:8].upper()}",
            event_id=evt.id,
            technician_id=technician_id,
            zone_code=str(zone_code).upper().strip()[:32],
            shift_window=str(shift_window)[:32],
            status='CONFIRMED',
        )
        db.session.add(slot)
        db.session.commit()
        confirmed_cnt = StandbyRosterSlot.query.filter_by(event_id=evt.id, status='CONFIRMED').count()
        total_cap = sum(q.max_bookings for q in ZoneCapacityQuota.query.filter_by(event_id=evt.id).all())
        staffing = compute_recommended_standby_count(total_cap or 10, evt.demand_factor, confirmed_cnt)
        return {'slot': slot.to_dict(), 'staffing': staffing}

    @staticmethod
    def book_holiday_slot(quota_id: int, booking_id: int) -> dict:
        quota = db.session.get(ZoneCapacityQuota, quota_id)
        if not quota:
            raise HolidayCapacityError("Zone quota not found", 404)
        if quota.blackout_active:
            raise HolidayCapacityError(f"Zone {quota.zone_code} is under holiday blackout", 422)
        if quota.booked_count >= quota.max_bookings:
            raise HolidayCapacityError(f"Holiday slot quota exhausted for {quota.zone_code}", 422)
        evt = db.session.get(HolidayCalendarEvent, quota.event_id)
        quota.booked_count += 1
        resv = HolidayCapacityReservation(
            reservation_ref=f"HRES-{uuid.uuid4().hex[:10].upper()}",
            quota_id=quota.id,
            booking_id=booking_id,
            bonus_committed_inr=evt.overtime_bonus_inr if evt else 0.0,
        )
        db.session.add(resv)
        db.session.commit()
        return {'reservation': resv.to_dict(), 'quota': quota.to_dict()}
