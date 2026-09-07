"""
FIXCONNECT - Diagnostic Decision Trees Unit Tests (tests/test_diagnostic_trees.py)
Validates decision tree traversal, leaf fault resolution, and safety protocols.
"""

import pytest
from backend.services.diagnostic_tree_service import DiagnosticTreeService


def test_washing_machine_tree_start_and_traversal():
    start = DiagnosticTreeService.start_diagnostic_session("Washing Machine")
    assert start is not None
    assert start["node_id"] == "WM_START"
    assert "power ON" in start["prompt"]

    # If power is NO -> goes to power supply dead check
    step2 = DiagnosticTreeService.answer_step("Washing Machine", "WM_START", answer_yes=False)
    assert step2["success"] is True
    assert step2["next_node"]["node_id"] == "WM_POWER_SUPPLY_DEAD"

    # If 230V is NOT present inside -> leaf: cord / EMI filter replace
    step3 = DiagnosticTreeService.answer_step("Washing Machine", "WM_POWER_SUPPLY_DEAD", answer_yes=False)
    assert step3["success"] is True
    assert step3["is_leaf"] is True
    assert "EMI filter" in step3["next_node"]["root_cause"]
    assert step3["next_node"]["parts_cost_range"]["min"] > 0


def test_washing_machine_drain_leaf_resolution():
    # Start -> Yes (Powers on) -> WM_FILL_TEST
    s1 = DiagnosticTreeService.answer_step("Washing Machine", "WM_START", answer_yes=True)
    assert s1["next_node"]["node_id"] == "WM_FILL_TEST"

    # WM_FILL_TEST -> Yes (Fills water) -> WM_DRUM_ROTATE_TEST
    s2 = DiagnosticTreeService.answer_step("Washing Machine", "WM_FILL_TEST", answer_yes=True)
    assert s2["next_node"]["node_id"] == "WM_DRUM_ROTATE_TEST"

    # WM_DRUM_ROTATE_TEST -> Yes (Agitates) -> WM_DRAIN_TEST
    s3 = DiagnosticTreeService.answer_step("Washing Machine", "WM_DRUM_ROTATE_TEST", answer_yes=True)
    assert s3["next_node"]["node_id"] == "WM_DRAIN_TEST"

    # WM_DRAIN_TEST -> No (Does not drain) -> WM_DRAIN_FILTER_INSPECT
    s4 = DiagnosticTreeService.answer_step("Washing Machine", "WM_DRAIN_TEST", answer_yes=False)
    assert s4["next_node"]["node_id"] == "WM_DRAIN_FILTER_INSPECT"

    # WM_DRAIN_FILTER_INSPECT -> Yes (Found coin/lint) -> WM_CLEAR_COIN_FILTER (Leaf, ₹0 part)
    s5 = DiagnosticTreeService.answer_step("Washing Machine", "WM_DRAIN_FILTER_INSPECT", answer_yes=True)
    assert s5["is_leaf"] is True
    assert s5["next_node"]["parts_cost_range"]["min"] == 0.0
    assert s5["next_node"]["parts_cost_range"]["max"] == 0.0


def test_refrigerator_cooling_tree_traversal():
    start = DiagnosticTreeService.start_diagnostic_session("Refrigerator")
    assert start is not None
    assert start["node_id"] == "RF_START"

    # If compressor is NOT running -> RF_PTC_RELAY_CHECK
    s1 = DiagnosticTreeService.answer_step("Refrigerator", "RF_START", answer_yes=False)
    assert s1["next_node"]["node_id"] == "RF_PTC_RELAY_CHECK"

    # If PTC rattles -> Leaf: RF_PTC_RELAY_REPLACE
    s2 = DiagnosticTreeService.answer_step("Refrigerator", "RF_PTC_RELAY_CHECK", answer_yes=True)
    assert s2["is_leaf"] is True
    assert "PTC ceramic starter disc" in s2["next_node"]["root_cause"]


def test_list_all_leaf_faults():
    wm_leaves = DiagnosticTreeService.list_all_leaf_faults("Washing Machine")
    assert len(wm_leaves) >= 6
    for l in wm_leaves:
        assert l["is_leaf"] is True
        assert l["root_cause"] is not None
        assert l["estimated_fix_time_mins"] > 0
