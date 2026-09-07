"""
FIXCONNECT - Enterprise Technician Roster, Shift Management & Capacity Optimization (backend/services/technician_roster_service.py)
Automated workforce shift planning, emergency standby rotas, Vijayawada regional holiday calendars,
and skill coverage density optimization across all three municipal zones (Circle I, Circle II, Circle III).

STRICT ZERO EXTERNAL API DEPENDENCY.
"""

from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from datetime import datetime, date, timedelta, time
from enum import Enum


class ShiftSlot(Enum):
    MORNING = "MORNING"        # 08:30 AM - 12:30 PM
    AFTERNOON = "AFTERNOON"    # 01:00 PM - 05:00 PM
    EVENING = "EVENING"        # 05:30 PM - 08:30 PM
    EMERGENCY_STANDBY = "EMERGENCY_STANDBY"


class RosterStatus(Enum):
    ON_DUTY = "ON_DUTY"
    STANDBY = "STANDBY"
    ON_LEAVE = "ON_LEAVE"
    COMPULSORY_REST = "COMPULSORY_REST"


@dataclass
class TechnicianShift:
    shift_id: str
    technician_id: int
    technician_name: str
    shift_date: str
    slot: ShiftSlot
    primary_zone: str
    assigned_skills: List[str]
    status: RosterStatus
    max_capacity_jobs: int = 4
    current_assigned_jobs: int = 0


class TechnicianRosterService:
    """Manages technician workforce capacity, shifts, and holiday rotas."""

    _shifts: Dict[str, TechnicianShift] = {}

    # Andhra Pradesh 2026 Gazetted & Festival Holidays
    AP_HOLIDAYS_2026 = {
        "2026-01-14": "Bhogi (Makar Sankranti Eve)",
        "2026-01-15": "Sankranti / Pongal",
        "2026-01-16": "Kanuma (Cattle Thanksgiving)",
        "2026-01-26": "Republic Day",
        "2026-03-04": "Holi Festival",
        "2026-03-20": "Ugadi (Telugu New Year)",
        "2026-03-27": "Sri Rama Navami",
        "2026-08-15": "Independence Day",
        "2026-09-04": "Vinayaka Chavithi",
        "2026-10-19": "Maha Navami (Dasara)",
        "2026-10-20": "Vijayadasami (Dasara)",
        "2026-11-08": "Deepavali (Diwali)",
        "2026-12-25": "Christmas Day"
    }

    @classmethod
    def initialize_default_roster(cls):
        if cls._shifts:
            return

        # Seed initial roster for current month
        today = date.today()
        base_techs = [
            (1, "Suresh Kumar", "Circle II", ["Washing Machine", "Refrigerator"]),
            (2, "Ramesh Naidu", "Circle III", ["Air Conditioner", "Refrigerator"]),
            (3, "Venkatesh Rao", "Circle I", ["Washing Machine", "Microwave"]),
            (4, "Koteswara Rao", "Circle III", ["Air Conditioner", "Water Purifier"]),
            (5, "Anji Reddy", "Circle II", ["Television", "Microwave"])
        ]

        for offset in range(-2, 8):
            curr_date = today + timedelta(days=offset)
            date_str = curr_date.strftime('%Y-%m-%d')
            is_sunday = curr_date.weekday() == 6
            is_holiday = date_str in cls.AP_HOLIDAYS_2026

            for t_id, name, zone, skills in base_techs:
                for slot in [ShiftSlot.MORNING, ShiftSlot.AFTERNOON, ShiftSlot.EVENING]:
                    shift_id = f"SFT-{date_str}-{t_id}-{slot.value}"

                    # Sunday / Holiday standby rotation
                    if (is_sunday or is_holiday) and t_id not in [1, 2]:
                        st = RosterStatus.ON_LEAVE
                    elif is_sunday or is_holiday:
                        st = RosterStatus.STANDBY
                    else:
                        st = RosterStatus.ON_DUTY

                    s = TechnicianShift(
                        shift_id=shift_id,
                        technician_id=t_id,
                        technician_name=name,
                        shift_date=date_str,
                        slot=slot,
                        primary_zone=zone,
                        assigned_skills=skills,
                        status=st,
                        max_capacity_jobs=2 if (is_sunday or is_holiday) else 4,
                        current_assigned_jobs=0
                    )
                    cls._shifts[shift_id] = s

    @classmethod
    def get_available_technicians_for_slot(
        cls,
        target_date: str,
        slot_name: str,
        required_skill: str,
        zone: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieves rostered technicians available for assignment with slot capacity check.
        """
        cls.initialize_default_roster()
        available = []

        for s in cls._shifts.values():
            if s.shift_date == target_date and s.slot.value == slot_name:
                if s.status in [RosterStatus.ON_DUTY, RosterStatus.STANDBY]:
                    if required_skill in s.assigned_skills:
                        if not zone or s.primary_zone == zone:
                            if s.current_assigned_jobs < s.max_capacity_jobs:
                                available.append({
                                    "technician_id": s.technician_id,
                                    "technician_name": s.technician_name,
                                    "shift_id": s.shift_id,
                                    "primary_zone": s.primary_zone,
                                    "available_capacity": s.max_capacity_jobs - s.current_assigned_jobs,
                                    "is_standby": s.status == RosterStatus.STANDBY
                                })

        return available

    @classmethod
    def book_technician_shift_slot(
        cls,
        technician_id: int,
        target_date: str,
        slot_name: str
    ) -> Tuple[bool, str]:
        """Increments job count on technician's shift roster."""
        cls.initialize_default_roster()
        shift_id = f"SFT-{target_date}-{technician_id}-{slot_name}"
        shift = cls._shifts.get(shift_id)

        if not shift:
            return False, "Technician is not rostered for this shift slot"

        if shift.status not in [RosterStatus.ON_DUTY, RosterStatus.STANDBY]:
            return False, f"Technician is currently {shift.status.value}"

        if shift.current_assigned_jobs >= shift.max_capacity_jobs:
            return False, "Technician has reached maximum shift capacity limit"

        shift.current_assigned_jobs += 1
        return True, f"Shift slot reserved. Remaining capacity: {shift.max_capacity_jobs - shift.current_assigned_jobs}"

    @classmethod
    def get_zone_capacity_heatmap(cls, target_date: str) -> Dict[str, Any]:
        """Analyzes workforce coverage health across Vijayawada zones."""
        cls.initialize_default_roster()
        zones = {"Circle I": 0, "Circle II": 0, "Circle III": 0}
        total_capacity = 0
        total_booked = 0

        for s in cls._shifts.values():
            if s.shift_date == target_date and s.status in [RosterStatus.ON_DUTY, RosterStatus.STANDBY]:
                zones[s.primary_zone] = zones.get(s.primary_zone, 0) + (s.max_capacity_jobs - s.current_assigned_jobs)
                total_capacity += s.max_capacity_jobs
                total_booked += s.current_assigned_jobs

        utilization_rate = round((total_booked / max(1, total_capacity)) * 100.0, 1)

        return {
            "date": target_date,
            "is_ap_holiday": target_date in cls.AP_HOLIDAYS_2026,
            "holiday_name": cls.AP_HOLIDAYS_2026.get(target_date),
            "zone_available_slots": zones,
            "total_slots_capacity": total_capacity,
            "total_slots_booked": total_booked,
            "city_utilization_percent": utilization_rate,
            "health_status": "HIGH_SURGE" if utilization_rate > 80.0 else ("NORMAL" if utilization_rate > 30.0 else "SURPLUS_CAPACITY")
        }
