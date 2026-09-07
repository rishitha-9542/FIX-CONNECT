"""
FIXCONNECT - Enterprise Fault Code Intelligence Unit Tests (tests/test_fault_codes.py)
Tests fault code lookup across Samsung, LG, Voltas, Daikin, IFB, Bosch, Kent, Sony.
"""

import pytest
from backend.services.fault_code_service import FaultCodeService


def test_samsung_washing_machine_fault_codes():
    # Test 4C inlet error
    res_4c = FaultCodeService.lookup("Samsung", "4C")
    assert res_4c is not None
    assert res_4c["category"] == "Washing Machine"
    assert "Inlet" in res_4c["subsystem"] or "Water Intake" in res_4c["subsystem"]
    assert res_4c["suggested_spare_part_sku"] == "PRT-WM-001"

    # Test alt code 4E
    res_4e = FaultCodeService.lookup("Samsung", "4E")
    assert res_4e is not None
    assert res_4e["code"] == "4C"

    # Test 5C drain error
    res_5c = FaultCodeService.lookup("Samsung", "5C")
    assert res_5c is not None
    assert "Drain" in res_5c["description"]
    assert res_5c["typical_labor_minutes"] == 40

    # Test UB unbalance error
    res_ub = FaultCodeService.lookup("Samsung", "UB")
    assert res_ub is not None
    assert "Unbalanced" in res_ub["description"]


def test_lg_washing_machine_fault_codes():
    res_oe = FaultCodeService.lookup("LG", "OE")
    assert res_oe is not None
    assert res_oe["category"] == "Washing Machine"

    res_le = FaultCodeService.lookup("LG", "LE")
    assert res_le is not None
    assert "Motor Locked" in res_le["description"]
    assert res_le["suggested_spare_part_sku"] == "PRT-WM-006"


def test_voltas_and_daikin_ac_codes():
    v_e1 = FaultCodeService.lookup("Voltas", "E1")
    assert v_e1 is not None
    assert v_e1["category"] == "Air Conditioner"
    assert "Room Ambient" in v_e1["description"]

    d_u4 = FaultCodeService.lookup("Daikin", "U4")
    assert d_u4 is not None
    assert "Communication" in d_u4["description"]
    assert d_u4["typical_labor_minutes"] == 60


def test_search_by_symptom_keywords():
    matches = FaultCodeService.search_by_symptom("Washing Machine", "water not draining out")
    assert len(matches) > 0
    codes = [m["code"] for m in matches]
    assert "5C" in codes or "OE" in codes or "E18" in codes


def test_list_all_codes_for_category():
    rf_codes = FaultCodeService.list_all_codes_for_category("Refrigerator")
    assert len(rf_codes) >= 3
    for c in rf_codes:
        assert c["category"] == "Refrigerator"
