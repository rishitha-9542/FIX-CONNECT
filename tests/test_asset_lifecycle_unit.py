"""
Unit tests for Domain 31 Asset Lifecycle depreciation engine, IoT error decoder, and validators.
"""

from datetime import date, timedelta
import pytest

from backend.domains.asset_lifecycle.depreciation_engine import (
    compute_declining_book_value,
    decode_error_code,
    evaluate_repair_vs_replace,
)
from backend.domains.asset_lifecycle.validators import (
    AssetValidationError,
    validate_asset_payload,
    validate_telemetry_payload,
)


def test_error_code_decoding_and_voltage_escalation():
    res = decode_error_code('AIR_CONDITIONER', 'E1', voltage_v=262.0, ambient_temp_c=44.0)
    assert res['component_subsystem'] == 'INDOOR_COIL_SENSOR'
    assert res['severity'] == 'HIGH'
    assert res['auto_pm_triggered'] is True
    assert res['estimated_repair_cost_inr'] > 1450.0


def test_declining_book_value_and_ber_replace_vs_repair():
    old_date = (date.today() - timedelta(days=365 * 7)).isoformat()
    dep = compute_declining_book_value(35000.0, old_date, expected_lifespan_years=8)
    assert 4200.0 <= dep['declining_book_value_inr'] < 18000.0

    replace_decision = evaluate_repair_vs_replace(
        purchase_price_inr=35000.0,
        purchase_date_iso=old_date,
        expected_lifespan_years=8,
        annual_kwh_baseline=950.0,
        proposed_repair_cost_inr=14500.0,
        replacement_price_inr=38000.0,
    )
    assert replace_decision['recommendation'] == 'REPLACE_RECOMMENDED'
    assert replace_decision['ber_ratio'] >= 0.65

    recent_date = (date.today() - timedelta(days=365)).isoformat()
    repair_decision = evaluate_repair_vs_replace(
        purchase_price_inr=42000.0,
        purchase_date_iso=recent_date,
        expected_lifespan_years=10,
        annual_kwh_baseline=400.0,
        proposed_repair_cost_inr=1800.0,
        replacement_price_inr=45000.0,
    )
    assert repair_decision['recommendation'] == 'REPAIR_RECOMMENDED'


def test_asset_and_telemetry_validators():
    clean = validate_asset_payload({
        'category': 'ac',
        'brand': 'Daikin',
        'model_number': 'FTKF50',
        'purchase_date': '2024-05-10',
        'purchase_price_inr': 41000,
    })
    assert clean['category'] == 'AIR_CONDITIONER'

    with pytest.raises(AssetValidationError):
        validate_asset_payload({
            'category': 'UNKNOWN_DEVICE',
            'brand': 'X',
            'model_number': 'Y',
            'purchase_date': '2024-05-10',
            'purchase_price_inr': 10000,
        })

    with pytest.raises(AssetValidationError):
        validate_telemetry_payload({'error_code': '!'})
