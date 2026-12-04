"""
FIXCONNECT - Intelligent Technician Slot Dispatcher & Route Scheduler (backend/services/scheduler_service.py)
Manages appointment slots, travel-time buffers between Vijayawada localities,
collision detection, and SQLite-backed slot reservations across restarts.
STRICT ZERO EXTERNAL API DEPENDENCY - 100% Local Haversine Matrix.
"""

import math
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from flask import has_app_context

VIJAYAWADA_LOCALITIES = {
    "Benz Circle": {"lat": 16.5062, "lon": 80.6480, "pincode": "520010"},
    "Governorpet": {"lat": 16.5186, "lon": 80.6200, "pincode": "520002"},
    "One Town": {"lat": 16.5175, "lon": 80.6120, "pincode": "520001"},
    "Auto Nagar": {"lat": 16.4950, "lon": 80.6800, "pincode": "520007"},
    "Patamata": {"lat": 16.5010, "lon": 80.6620, "pincode": "520010"},
    "Moghalrajpuram": {"lat": 16.5120, "lon": 80.6430, "pincode": "520010"},
    "Gunadala": {"lat": 16.5250, "lon": 80.6650, "pincode": "520004"},
    "Bhavanipuram": {"lat": 16.5350, "lon": 80.5980, "pincode": "520012"},
    "Satyanarayanapuram": {"lat": 16.5260, "lon": 80.6320, "pincode": "520011"},
    "Gollapudi": {"lat": 16.5500, "lon": 80.5850, "pincode": "521225"}
}

STANDARD_SLOTS = [
    {"slot_id": "SLOT_09_11", "label": "09:00 AM - 11:00 AM", "start_hour": 9, "end_hour": 11, "period": "MORNING"},
    {"slot_id": "SLOT_11_13", "label": "11:30 AM - 01:30 PM", "start_hour": 11.5, "end_hour": 13.5, "period": "MORNING"},
    {"slot_id": "SLOT_14_16", "label": "02:30 PM - 04:30 PM", "start_hour": 14.5, "end_hour": 16.5, "period": "AFTERNOON"},
    {"slot_id": "SLOT_17_19", "label": "05:00 PM - 07:00 PM", "start_hour": 17, "end_hour": 19, "period": "EVENING"}
]


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates spherical distance between two coordinates in kilometers."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 2)


class AppointmentSlot:
    def __init__(
        self,
        slot_id: str,
        technician_id: int,
        slot_date: str,
        time_slot: str,
        booking_id: Optional[str] = None,
        is_booked: bool = False,
        locality: Optional[str] = None
    ):
        self.slot_id = slot_id
        self.technician_id = technician_id
        self.slot_date = slot_date
        self.time_slot = time_slot
        self.booking_id = booking_id
        self.is_booked = is_booked
        self.locality = locality

    def to_dict(self) -> Dict[str, Any]:
        return {
            "slot_id": self.slot_id,
            "technician_id": self.technician_id,
            "slot_date": self.slot_date,
            "time_slot": self.time_slot,
            "booking_id": self.booking_id,
            "is_booked": self.is_booked,
            "locality": self.locality
        }


class SchedulerService:
    """
    Intelligent Doorstep Appointment Scheduling Engine.
    Guarantees no double-booking, checks travel feasibility, and persists reservations.
    """

    _schedule: Dict[str, AppointmentSlot] = {}

    @staticmethod
    def _normalize_slot_id(time_slot: str) -> str:
        raw = str(time_slot or "").strip()
        slot_def = next(
            (s for s in STANDARD_SLOTS if s["label"] == raw or s["slot_id"] == raw.upper()),
            None,
        )
        if slot_def:
            return slot_def["slot_id"]
        upper = raw.upper()
        period_default = next((s for s in STANDARD_SLOTS if s["period"] == upper), None)
        if period_default:
            return period_default["slot_id"]
        return upper or "SLOT_09_11"

    @classmethod
    def _get_persisted_slot_map(cls, technician_id: int, target_date: str) -> Dict[str, AppointmentSlot]:
        slot_map: Dict[str, AppointmentSlot] = {}
        if has_app_context():
            from backend.models.scheduling import SlotReservation
            from backend.models import Booking

            rows = SlotReservation.query.filter_by(
                technician_id=int(technician_id),
                slot_date=str(target_date),
                is_booked=True,
            ).all()
            for r in rows:
                slot_map[r.slot_key] = AppointmentSlot(
                    slot_id=r.slot_id,
                    technician_id=r.technician_id,
                    slot_date=r.slot_date,
                    time_slot=r.time_slot,
                    booking_id=r.booking_id,
                    is_booked=True,
                    locality=r.locality,
                )

            try:
                parsed_date = datetime.strptime(str(target_date), "%Y-%m-%d").date()
                active_bookings = Booking.query.filter(
                    Booking.technician_id == int(technician_id),
                    Booking.booking_date == parsed_date,
                    Booking.status.notin_(["CANCELLED", "COMPLETED", "REPAIR_DEFERRED"]),
                ).all()
                for bk in active_bookings:
                    mapped_slot_id = cls._normalize_slot_id(bk.time_slot)
                    skey = f"{technician_id}_{target_date}_{mapped_slot_id}"
                    if skey not in slot_map:
                        slot_map[skey] = AppointmentSlot(
                            slot_id=mapped_slot_id,
                            technician_id=bk.technician_id,
                            slot_date=str(target_date),
                            time_slot=bk.time_slot,
                            booking_id=bk.id,
                            is_booked=True,
                            locality=bk.customer_area or "Benz Circle",
                        )
            except ValueError:
                pass
            return slot_map

        for k, v in cls._schedule.items():
            if v.technician_id == technician_id and v.slot_date == target_date and v.is_booked:
                slot_map[k] = v
        return slot_map

    @classmethod
    def calculate_travel_estimate(cls, from_locality: str, to_locality: str) -> Dict[str, Any]:
        """Calculates transit distance and required travel buffer in minutes across Vijayawada."""
        loc1 = VIJAYAWADA_LOCALITIES.get(from_locality, VIJAYAWADA_LOCALITIES["Benz Circle"])
        loc2 = VIJAYAWADA_LOCALITIES.get(to_locality, VIJAYAWADA_LOCALITIES["Governorpet"])

        distance_km = haversine_distance_km(loc1["lat"], loc1["lon"], loc2["lat"], loc2["lon"])
        transit_minutes = int(round((distance_km / 25.0) * 60 + 10))

        return {
            "from_locality": from_locality,
            "to_locality": to_locality,
            "distance_km": distance_km,
            "estimated_transit_minutes": max(15, transit_minutes),
            "feasible_within_buffer": transit_minutes <= 45
        }

    @classmethod
    def get_available_slots(
        cls,
        technician_id: int,
        target_date: str,
        customer_locality: str = "Benz Circle"
    ) -> List[Dict[str, Any]]:
        """Returns standard slots for a given date with availability status."""
        persisted = cls._get_persisted_slot_map(int(technician_id), str(target_date))
        slots_output = []

        for slot_def in STANDARD_SLOTS:
            slot_key = f"{technician_id}_{target_date}_{slot_def['slot_id']}"
            existing = persisted.get(slot_key)
            is_taken = existing.is_booked if existing else False

            transit_info = None
            if existing and existing.locality:
                transit_info = cls.calculate_travel_estimate(existing.locality, customer_locality)

            slots_output.append({
                "slot_id": slot_def["slot_id"],
                "label": slot_def["label"],
                "period": slot_def["period"],
                "is_available": not is_taken,
                "booked_by_booking_id": existing.booking_id if existing and is_taken else None,
                "travel_estimate": transit_info
            })

        return slots_output

    @classmethod
    def reserve_slot(
        cls,
        technician_id: int,
        slot_date: str,
        time_slot: str,
        booking_id: str,
        locality: str = "Benz Circle"
    ) -> Tuple[bool, str]:
        """Atomically reserves an appointment slot for a booking and persists to DB."""
        slot_id = cls._normalize_slot_id(time_slot)
        slot_key = f"{int(technician_id)}_{slot_date}_{slot_id}"

        if has_app_context():
            from backend.extensions import db
            from backend.models.scheduling import SlotReservation

            existing_row = db.session.get(SlotReservation, slot_key)
            if existing_row and existing_row.is_booked and existing_row.booking_id != booking_id:
                return False, f"Slot '{time_slot}' is already booked for this technician"
            if existing_row is None:
                existing_row = SlotReservation(
                    slot_key=slot_key,
                    technician_id=int(technician_id),
                    slot_date=str(slot_date),
                    slot_id=slot_id,
                    time_slot=str(time_slot),
                    booking_id=booking_id,
                    locality=locality,
                    is_booked=True,
                )
                db.session.add(existing_row)
            else:
                existing_row.time_slot = str(time_slot)
                existing_row.booking_id = booking_id
                existing_row.locality = locality
                existing_row.is_booked = True
            db.session.commit()
        else:
            if slot_key in cls._schedule and cls._schedule[slot_key].is_booked:
                return False, f"Slot '{time_slot}' is already booked for this technician"

        slot = AppointmentSlot(
            slot_id=slot_id,
            technician_id=int(technician_id),
            slot_date=str(slot_date),
            time_slot=str(time_slot),
            booking_id=booking_id,
            is_booked=True,
            locality=locality
        )
        cls._schedule[slot_key] = slot
        return True, f"Slot '{time_slot}' on {slot_date} successfully reserved for {booking_id}"

    @classmethod
    def release_slot(
        cls,
        technician_id: int,
        slot_date: str,
        time_slot: str,
        booking_id: Optional[str] = None,
    ) -> bool:
        """Frees an appointment slot upon cancellation or reschedule."""
        slot_id = cls._normalize_slot_id(time_slot)
        slot_key = f"{int(technician_id)}_{slot_date}_{slot_id}"
        released = False

        if has_app_context():
            from backend.extensions import db
            from backend.models.scheduling import SlotReservation

            query = SlotReservation.query.filter_by(technician_id=int(technician_id), slot_date=str(slot_date), is_booked=True)
            rows = query.all()
            for r in rows:
                if r.slot_key == slot_key or (booking_id and r.booking_id == booking_id):
                    r.is_booked = False
                    r.booking_id = None
                    released = True
            if released:
                db.session.commit()

        if slot_key in cls._schedule:
            cls._schedule[slot_key].is_booked = False
            cls._schedule[slot_key].booking_id = None
            released = True
        return released

    @classmethod
    def get_technician_daily_agenda(cls, technician_id: int, target_date: str) -> Dict[str, Any]:
        """Builds chronological route agenda with transit buffers between scheduled jobs."""
        persisted = cls._get_persisted_slot_map(int(technician_id), str(target_date))
        ordered_stops = []
        for sdef in STANDARD_SLOTS:
            skey = f"{technician_id}_{target_date}_{sdef['slot_id']}"
            if skey in persisted:
                item = persisted[skey].to_dict()
                item["label"] = sdef["label"]
                ordered_stops.append(item)

        legs = []
        total_travel_mins = 0
        for idx in range(len(ordered_stops) - 1):
            curr_loc = ordered_stops[idx].get("locality") or "Benz Circle"
            next_loc = ordered_stops[idx + 1].get("locality") or "Benz Circle"
            est = cls.calculate_travel_estimate(curr_loc, next_loc)
            legs.append(est)
            total_travel_mins += est["estimated_transit_minutes"]

        return {
            "technician_id": int(technician_id),
            "date": str(target_date),
            "total_booked_slots": len(ordered_stops),
            "total_estimated_transit_minutes": total_travel_mins,
            "stops": ordered_stops,
            "transit_legs": legs,
        }
