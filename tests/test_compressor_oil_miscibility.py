import pytest
from backend.services.compressor_oil_miscibility_service import (
    CompressorOilMiscibilityService,
    LubricantBaseType,
    OilReturnStatus
)


@pytest.fixture
def oil_service():
    return CompressorOilMiscibilityService()


def test_miscibility_compatibility_r32_poe(oil_service):
    res = oil_service.check_miscibility_compatibility("R32", LubricantBaseType.POE_POLYOL_ESTER)
    assert res["compatible"] is True
    assert res["iso_grade"] == 32
    assert res["is_fully_miscible"] is True


def test_miscibility_incompatibility_r32_mineral_oil(oil_service):
    res = oil_service.check_miscibility_compatibility("R32", LubricantBaseType.MINERAL_OIL_NAPHTHENIC)
    assert res["compatible"] is False
    assert "immiscible" in res["warning"].lower()


def test_minimum_oil_return_velocity(oil_service):
    # 5/8" line (ID ~ 0.555")
    v_min = oil_service.calculate_minimum_oil_return_velocity(line_id_inches=0.555, evap_temp_c=4.0)
    assert 700.0 <= v_min <= 1100.0


def test_suction_riser_dynamics_evaluation(oil_service):
    # High actual velocity (1400 FPM) -> Optimal return
    rep_opt = oil_service.evaluate_suction_riser_dynamics(
        refrigerant="R32",
        suction_pipe_od_inches=0.625,
        actual_velocity_fpm=1400.0
    )
    assert rep_opt.oil_return_status == OilReturnStatus.OPTIMAL_RETURN
    assert rep_opt.oil_trap_spacing_feet == 15.0

    # Low velocity (500 FPM) -> Oil logging hazard
    rep_low = oil_service.evaluate_suction_riser_dynamics(
        refrigerant="R32",
        suction_pipe_od_inches=0.625,
        actual_velocity_fpm=500.0
    )
    assert rep_low.oil_return_status == OilReturnStatus.OIL_LOGGING_HAZARD
    assert "hazard" in rep_low.crankcase_oil_level_safeguard.lower()
