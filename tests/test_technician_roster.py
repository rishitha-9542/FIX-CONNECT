"""
FIXCONNECT - Technician Roster & Capacity Unit Tests (tests/test_technician_roster.py)
Tests shift roster scheduling, slot booking limits, and zone capacity heatmaps.
"""

import pytest
from datetime import date
from backend.services.technician_roster_service import TechnicianRosterService, ShiftSlot


def test_technician_shift_availability_lookup():
    today_str = date.today().strftime('%Y-%m-%d')
    available = TechnicianRosterService.get_available_technicians_for_slot(
        target_date=today_str,
        slot_name="MORNING",
        required_skill="Washing Machine"
    )

    assert len(available) >= 1
    for t in available:
        assert t["available_capacity"] > 0


def test_technician_shift_capacity_limit_enforcement():
    today_str = date.today().strftime('%Y-%m-%d')
    # Book all 4 capacity slots for technician 1
    for _ in range(4):
        ok, msg = TechnicianRosterService.book_technician_shift_slot(
            technician_id=1,
            target_date=today_str,
            slot_name="AFTERNOON"
        )

    # 5th attempt must fail with capacity limit
    ok5, msg5 = TechnicianRosterService.book_technician_shift_slot(
        technician_id=1,
        target_date=today_str,
        slot_name="AFTERNOON"
    )
    assert ok5 is False
    assert "capacity limit" in msg5.lower()


def test_zone_capacity_heatmap():
    today_str = date.today().strftime('%Y-%m-%d')
    heatmap = TechnicianRosterService.get_zone_capacity_heatmap(today_str)

    assert heatmap["date"] == today_str
    assert "zone_available_slots" in heatmap
    assert heatmap["total_slots_capacity"] > 0
