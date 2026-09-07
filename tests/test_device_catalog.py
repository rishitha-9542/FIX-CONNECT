"""
FIXCONNECT - Device Catalog & Cross-Category Validation Tests
Verifies:
1. All 10 device categories are defined.
2. Desktop PC displays only PC brands and models.
3. Desktop PC strictly rejects washing-machine models (Front Load, Top Load, Semi-Automatic, etc.).
4. Cascading compatibility works across categories (Laptop, Mobile, AC, Microwave, etc.).
5. Backend booking validation rejects invalid combinations.
"""

import pytest
from backend.validators.device_catalog import (
    DEVICE_CATEGORIES,
    canonicalize_category,
    validate_device_compatibility
)
from backend.validators.input_validators import validate_booking_input


def test_all_ten_categories_present():
    expected_categories = [
        'Desktop PC',
        'Laptop',
        'Mobile & Tablet',
        'Microwave',
        'Printer',
        'Kitchen Appliances',
        'Washing Machine',
        'Refrigerator',
        'Air Conditioner',
        'Television'
    ]
    for cat in expected_categories:
        assert cat in DEVICE_CATEGORIES
        data = DEVICE_CATEGORIES[cat]
        assert len(data['brands']) >= 4
        assert len(data['models']) >= 4
        assert len(data['exclusive_keywords']) >= 3


def test_canonicalize_category():
    assert canonicalize_category('Desktop PC') == 'Desktop PC'
    assert canonicalize_category('desktop') == 'Desktop PC'
    assert canonicalize_category('computer') == 'Desktop PC'
    assert canonicalize_category('Washing Machine') == 'Washing Machine'
    assert canonicalize_category('washer') == 'Washing Machine'
    assert canonicalize_category('air conditioner') == 'Air Conditioner'
    assert canonicalize_category('ac') == 'Air Conditioner'


def test_desktop_pc_valid_combinations():
    valid_pc_models = [
        'Tower PC',
        'Mini PC',
        'All-in-One',
        'Workstation',
        'Gaming Rig',
        'Custom ATX Mid-Tower PC',
        'Pavilion Desktop Tower',
        'OptiPlex Micro / SFF Tower',
        'IdeaCentre 5i Tower'
    ]
    for model in valid_pc_models:
        ok, msg = validate_device_compatibility('Desktop PC', 'HP', model)
        assert ok is True, f"Expected {model} to be valid for Desktop PC, got error: {msg}"


def test_desktop_pc_rejects_washing_machine_models():
    wm_models = [
        'Front Load Fully Automatic',
        'Top Load Fully Automatic',
        'Semi-Automatic Twin Tub',
        'Inverter Direct Drive Model',
        'Washer Dryer Combo'
    ]
    for model in wm_models:
        ok, msg = validate_device_compatibility('Desktop PC', 'HP', model)
        assert ok is False, f"Expected {model} to be rejected for Desktop PC"
        assert "incompatible with category 'Desktop PC'" in msg


def test_laptop_rejects_refrigerator_and_washing_machine_models():
    incompatible = [
        'Double Door Frost Free',
        'Front Load Fully Automatic',
        'Single Door Direct Cool',
        'Split Inverter AC'
    ]
    for model in incompatible:
        ok, msg = validate_device_compatibility('Laptop', 'Dell', model)
        assert ok is False, f"Expected {model} to be rejected for Laptop"
        assert "incompatible with category 'Laptop'" in msg


def test_washing_machine_accepts_washing_machine_models():
    wm_models = [
        'Front Load Fully Automatic',
        'Top Load Fully Automatic',
        'Semi-Automatic Twin Tub',
        'Inverter Direct Drive Model',
        'Inverter 7kg'
    ]
    for model in wm_models:
        ok, msg = validate_device_compatibility('Washing Machine', 'Samsung', model)
        assert ok is True, f"Expected {model} to be accepted for Washing Machine, got: {msg}"


def test_validate_booking_input_rejects_desktop_pc_with_washing_machine_model():
    bad_payload = {
        'technician_id': 1,
        'device_category': 'Desktop PC',
        'device_brand': 'HP',
        'device_model': 'Front Load Fully Automatic',
        'problem_description': 'Computer is not powering on after storm',
        'booking_date': '2026-09-10',
        'time_slot': 'MORNING',
        'address': 'Benz Circle, Vijayawada',
        'pincode': '520010'
    }
    is_valid, errors = validate_booking_input(bad_payload)
    assert is_valid is False
    assert any("incompatible with category 'Desktop PC'" in err for err in errors)


def test_validate_booking_input_accepts_desktop_pc_with_pc_model():
    good_payload = {
        'technician_id': 1,
        'device_category': 'Desktop PC',
        'device_brand': 'HP',
        'device_model': 'Tower PC',
        'problem_description': 'Computer is not powering on after storm',
        'booking_date': '2026-09-10',
        'time_slot': 'MORNING',
        'address': 'Benz Circle, Vijayawada',
        'pincode': '520010'
    }
    is_valid, errors = validate_booking_input(good_payload)
    assert is_valid is True, f"Expected valid booking, got errors: {errors}"
