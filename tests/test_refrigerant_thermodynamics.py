import pytest
from backend.services.refrigerant_thermodynamics_service import (
    RefrigerantThermodynamicsService,
    RefrigerantType,
    ExpansionDeviceType,
    SystemChargeStatus
)


@pytest.fixture
def thermo_service():
    return RefrigerantThermodynamicsService()


def test_pressure_conversion(thermo_service):
    bar_abs = thermo_service.psig_to_bar_absolute(0.0)
    assert abs(bar_abs - 1.013) < 0.05

    psig = thermo_service.bar_absolute_to_psig(bar_abs)
    assert abs(psig - 0.0) < 0.01


def test_saturation_pressure_calculation(thermo_service):
    # R32 saturation pressure at 0 C should be around 7.5 - 8.5 bar abs
    p_r32_0c = thermo_service.calculate_saturation_pressure_bar(RefrigerantType.R32, 0.0)
    assert 7.0 <= p_r32_0c <= 9.0

    # R134a at 0 C should be around 2.5 - 3.2 bar abs
    p_r134a_0c = thermo_service.calculate_saturation_pressure_bar(RefrigerantType.R134A, 0.0)
    assert 2.5 <= p_r134a_0c <= 3.5

    # Check inversion consistency: T(P(T)) == T
    t_calc = thermo_service.calculate_saturation_temperature_celsius(RefrigerantType.R32, p_r32_0c)
    assert abs(t_calc - 0.0) < 0.2


def test_target_superheat_and_subcooling(thermo_service):
    target_sh = thermo_service.calculate_target_superheat(indoor_wet_bulb_f=64.0, outdoor_dry_bulb_f=95.0)
    assert target_sh > 0.0

    target_sc = thermo_service.calculate_target_subcooling(ExpansionDeviceType.TXV, ambient_temp_c=35.0)
    assert target_sc == 6.0


def test_diagnose_refrigerant_charge_normal(thermo_service):
    # Typical normal R32 operating conditions
    # Suction 115 psig -> ~3.5 C evap temp. Line temp = 10 C -> Superheat = 6.5 K
    # Liquid 380 psig -> ~42 C cond temp. Line temp = 36 C -> Subcooling = 6.0 K
    res = thermo_service.diagnose_refrigerant_charge(
        refrigerant=RefrigerantType.R32,
        expansion_device=ExpansionDeviceType.TXV,
        suction_pressure_psig=115.0,
        suction_line_temp_c=10.0,
        liquid_pressure_psig=380.0,
        liquid_line_temp_c=36.0,
        outdoor_ambient_c=35.0
    )
    assert res.refrigerant == RefrigerantType.R32
    assert res.charge_status == SystemChargeStatus.NORMAL
    assert "thermal tolerances" in res.recommended_action


def test_diagnose_refrigerant_charge_undercharge(thermo_service):
    # High superheat (>14K), low subcooling (<2.5K)
    res = thermo_service.diagnose_refrigerant_charge(
        refrigerant=RefrigerantType.R32,
        expansion_device=ExpansionDeviceType.TXV,
        suction_pressure_psig=80.0,
        suction_line_temp_c=25.0, # High superheat
        liquid_pressure_psig=290.0,
        liquid_line_temp_c=34.0, # Very low subcooling
        outdoor_ambient_c=35.0
    )
    assert res.charge_status in [SystemChargeStatus.UNDERCHARGED_LEAK, SystemChargeStatus.CRITICALLY_LOW_GAS]
    assert len(res.safety_hazard_notes) > 0


def test_generate_pt_chart(thermo_service):
    chart = thermo_service.generate_pt_chart(RefrigerantType.R410A, start_temp_c=0.0, end_temp_c=20.0, step_c=10.0)
    assert len(chart) == 3
    assert chart[0]["temp_c"] == 0.0
    assert chart[0]["pressure_psig"] > 100.0
