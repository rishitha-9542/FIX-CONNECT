import pytest
from backend.services.chiller_plant_cop_service import (
    ChillerPlantCOPService,
    ChillerSensorTelemetry,
    ChillerOperatingEfficiencyBand
)


@pytest.fixture
def chiller_service():
    return ChillerPlantCOPService()


def test_cooling_tonnage_calculation(chiller_service):
    # 1200 GPM chilled water flow, CHWS = 7C, CHWR = 12C (Delta T = 5C = 9F)
    # Tons = (1200 * 9) / 24 = 450 Tons
    tons = chiller_service.calculate_cooling_tonnage(flow_gpm=1200.0, chws_temp_c=7.0, chwr_temp_c=12.0)
    assert 445.0 <= tons <= 455.0


def test_cop_and_kw_per_ton(chiller_service):
    # 450 Tons with 260 kW electrical power
    cop = chiller_service.calculate_cop(cooling_tons=450.0, electrical_kw=260.0)
    assert 5.8 <= cop <= 6.3

    kw_ton = chiller_service.calculate_kw_per_ton(cop)
    assert 0.55 <= kw_ton <= 0.65


def test_ahri_iplv_calculation(chiller_service):
    # Standard weighting test
    iplv = chiller_service.calculate_ahri_iplv(cop_100=5.5, cop_75=6.8, cop_50=8.2, cop_25=9.0)
    assert 6.5 <= iplv <= 8.5


def test_evaluate_plant_efficiency_optimal(chiller_service):
    telemetry = ChillerSensorTelemetry(
        chiller_id="CH-VJA-PVP-01",
        chilled_water_supply_temp_c=7.0,
        chilled_water_return_temp_c=12.5,
        chilled_water_flow_gpm=1200.0,
        condenser_water_supply_temp_c=30.0,
        condenser_water_return_temp_c=35.0,
        condenser_water_flow_gpm=1500.0,
        ambient_wet_bulb_temp_c=27.0,
        compressor_electrical_power_kw=280.0,
        motor_vfd_speed_pct=85.0
    )
    rep = chiller_service.evaluate_plant_efficiency(telemetry)
    assert rep.chiller_id == "CH-VJA-PVP-01"
    assert rep.cooling_capacity_tons > 400.0
    assert rep.efficiency_band in [ChillerOperatingEfficiencyBand.SUPER_EFFICIENT, ChillerOperatingEfficiencyBand.STANDARD_OPTIMAL]
    assert rep.low_delta_t_syndrome_flag is False
