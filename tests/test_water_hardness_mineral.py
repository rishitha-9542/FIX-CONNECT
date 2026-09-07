import pytest
from backend.services.water_hardness_mineral_service import (
    WaterHardnessMineralService,
    WaterHardnessCategory,
    ScalingTendency
)


@pytest.fixture
def water_service():
    return WaterHardnessMineralService()


def test_hardness_classification(water_service):
    assert water_service.classify_hardness(45.0) == WaterHardnessCategory.SOFT
    assert water_service.classify_hardness(95.0) == WaterHardnessCategory.MODERATELY_HARD
    assert water_service.classify_hardness(150.0) == WaterHardnessCategory.HARD
    assert water_service.classify_hardness(250.0) == WaterHardnessCategory.VERY_HARD


def test_langelier_saturation_index_calculation(water_service):
    lsi, p_hs = water_service.calculate_langelier_saturation_index(
        tds_ppm=400.0,
        temp_c=25.0,
        calcium_mg_l=160.0,
        alkalinity_mg_l=180.0,
        ph=7.8
    )
    # LSI should be positive indicating scaling tendency
    assert lsi > 0.0
    assert 6.0 <= p_hs <= 8.5


def test_scaling_tendency_evaluation(water_service):
    assert water_service.evaluate_scaling_tendency(-0.8) == ScalingTendency.CORROSIVE
    assert water_service.evaluate_scaling_tendency(0.1) == ScalingTendency.BALANCED
    assert water_service.evaluate_scaling_tendency(0.9) == ScalingTendency.MILD_SCALING
    assert water_service.evaluate_scaling_tendency(1.8) == ScalingTendency.HEAVY_SCALING


def test_diagnose_appliance_water_impact_autonagar(water_service):
    # Auto Nagar (Ward 10) has deep borewell high TDS
    diag = water_service.diagnose_appliance_water_impact(ward_id=10, appliance_type="geyser")
    assert diag.ward_id == 10
    assert diag.water_hardness in [WaterHardnessCategory.HARD, WaterHardnessCategory.VERY_HARD]
    assert diag.scaling_tendency in [ScalingTendency.MILD_SCALING, ScalingTendency.HEAVY_SCALING]
    assert diag.recommended_descaling_frequency_days <= 90
    assert "descaling" in diag.action_advisory.lower()


def test_diagnose_appliance_water_impact_onetown(water_service):
    # One Town (Ward 26) has municipal Krishna river water
    diag = water_service.diagnose_appliance_water_impact(ward_id=26, appliance_type="washing_machine")
    assert diag.ward_id == 26
    assert diag.detergent_efficiency_pct > 75.0
    assert diag.recommended_descaling_frequency_days >= 90
