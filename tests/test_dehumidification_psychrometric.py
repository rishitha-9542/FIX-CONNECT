import pytest
from backend.services.dehumidification_psychrometric_service import (
    DehumidificationPsychrometricService,
    DehumidificationComfortStatus
)


@pytest.fixture
def psych_service():
    return DehumidificationPsychrometricService()


def test_saturation_vapor_pressure(psych_service):
    # At 20 C, e_sat should be ~23.4 hPa
    e_20 = psych_service.calculate_saturation_vapor_pressure(20.0)
    assert 22.5 <= e_20 <= 24.5

    # At 35 C, e_sat should be ~56.2 hPa
    e_35 = psych_service.calculate_saturation_vapor_pressure(35.0)
    assert 54.0 <= e_35 <= 58.0


def test_dew_point_calculation(psych_service):
    # At 30 C and 70% RH, dew point should be ~24 C
    td = psych_service.calculate_dew_point(30.0, 70.0)
    assert 23.0 <= td <= 25.0

    # At 100% RH, dew point equals dry bulb
    td_100 = psych_service.calculate_dew_point(25.0, 100.0)
    assert abs(td_100 - 25.0) < 0.5


def test_evaluate_air_state(psych_service):
    state = psych_service.evaluate_air_state(dry_bulb_c=32.0, rh_pct=75.0)
    assert state.comfort_status == DehumidificationComfortStatus.OPPRESSIVE_MUGGY
    assert state.humidity_ratio_g_kg > 20.0
    assert state.enthalpy_kj_kg > 80.0


def test_ac_dehumidification_rate(psych_service):
    # 400 CFM 1-Ton split AC operating in Vijayawada monsoon (30 C, 80% RH)
    report = psych_service.calculate_ac_dehumidification_rate(
        airflow_cfm=400.0,
        entering_temp_c=30.0,
        entering_rh_pct=80.0,
        leaving_temp_c=12.0,
        leaving_rh_pct=90.0
    )
    assert report.total_capacity_kw > 3.0
    assert report.latent_capacity_kw > 1.0
    assert report.condensate_removal_rate_liters_per_hour > 1.0
    assert report.recommended_ac_mode == "DRY_DEHUMIDIFY_MODE"
