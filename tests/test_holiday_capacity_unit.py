"""
Unit tests for Holiday Capacity planner & validators (Domain 47).
"""

import pytest
from backend.domains.holiday_capacity.capacity_planner import compute_recommended_standby_count
from backend.domains.holiday_capacity.validators import HolidayCapacityError, validate_event_payload


def test_standby_deficit_calculation():
    res = compute_recommended_standby_count(max_bookings=12, demand_factor=1.5, confirmed_count=4)
    assert res['recommended_technicians'] == 6
    assert res['standby_deficit'] == 2


def test_event_validator_rejects_bad_date():
    with pytest.raises(HolidayCapacityError):
        validate_event_payload({'event_name': 'Pongal', 'city_code': 'MAA', 'event_date': 'bad-date'})
