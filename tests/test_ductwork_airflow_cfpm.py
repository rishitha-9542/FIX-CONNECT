import pytest
from backend.services.ductwork_airflow_cfpm_service import (
    DuctworkAirflowCFPMService,
    DuctSegmentDimension,
    DuctMaterialType,
    FilterMervRating
)


@pytest.fixture
def duct_service():
    return DuctworkAirflowCFPMService()


def test_velocity_and_velocity_pressure_calculation(duct_service):
    # Duct 12x12 inches -> Area = 1.0 sq.ft
    # Airflow = 800 CFM -> Velocity = 800 FPM
    area = 1.0
    vel = duct_service.calculate_air_velocity_fpm(800.0, area)
    assert vel == 800.0

    vp = duct_service.calculate_velocity_pressure(vel)
    # VP = (800 / 4005)^2 = ~0.040 in. w.g.
    assert 0.035 <= vp <= 0.045


def test_colebrook_friction_factor(duct_service):
    # Typical turbulent flow in GI duct
    f = duct_service.solve_colebrook_friction_factor(reynolds=50000.0, relative_roughness=0.0005)
    assert 0.015 <= f <= 0.030


def test_friction_loss_per_100ft(duct_service):
    loss = duct_service.calculate_friction_loss_per_100ft(velocity_fpm=800.0, hydraulic_dia_inches=12.0)
    assert 0.04 <= loss <= 0.15


def test_airflow_balance_report(duct_service):
    duct = DuctSegmentDimension(width_inches=14.0, height_inches=10.0, length_feet=30.0)
    report = duct_service.evaluate_airflow_balance(
        airflow_cfm=600.0,
        duct=duct,
        filter_merv=FilterMervRating.MERV_8_STANDARD
    )
    assert report.airflow_cfm == 600.0
    assert report.air_velocity_fpm > 500.0
    assert report.external_static_pressure_in_wg > 0.10
    assert report.sensible_cooling_capacity_btu_hr > 10000.0
    assert report.is_velocity_noise_acceptable is True
