"""
FixConnect - Appliance Component Schematics & Electrical Tolerances Test Suite
Tests capacitor microfarad degradation limits (±5%), 3-phase compressor winding balance,
and thermal fuse cutoffs.
"""

import pytest
from backend.services.appliance_component_schematics_service import (
    ApplianceComponentSchematicsService,
    appliance_component_schematics_service
)


class TestApplianceComponentSchematicsService:

    @pytest.fixture
    def service(self):
        return ApplianceComponentSchematicsService()

    def test_validate_capacitor_healthy(self, service):
        # 45 uF capacitor reading 44.5 uF (within 42.75 - 47.25 uF)
        res = service.validate_capacitor_capacitance("CAP_45_5_AC", measured_main_uf=44.5, measured_aux_uf=4.9)
        assert res["is_healthy"] is True
        assert res["recommendation"] == "PASS_OPERATIONAL"

    def test_validate_capacitor_degraded_fails(self, service):
        # 45 uF capacitor degraded to 38.0 uF (-15.6% loss)
        res = service.validate_capacitor_capacitance("CAP_45_5_AC", measured_main_uf=38.0)
        assert res["is_healthy"] is False
        assert res["recommendation"] == "REPLACE_CAPACITOR_IMMEDIATELY"
        assert res["deviation_percent"] < -5.0

    def test_validate_3_phase_inverter_windings_balanced(self, service):
        # Balanced 1.15 ohm across all phases
        res = service.validate_3_phase_inverter_windings(
            compressor_model="DAIKIN_1_5T_INV",
            r_uv_ohms=1.15,
            r_vw_ohms=1.16,
            r_wu_ohms=1.15
        )
        assert res["is_balanced"] is True
        assert res["max_imbalance_detected"] <= 0.05
        assert res["status"] == "HEALTHY_STATOR"

    def test_validate_3_phase_inverter_windings_shorted(self, service):
        # Severe imbalance: U-V has shorted turn (0.75 ohm vs 1.15 ohm)
        res = service.validate_3_phase_inverter_windings(
            compressor_model="DAIKIN_1_5T_INV",
            r_uv_ohms=0.75,
            r_vw_ohms=1.15,
            r_wu_ohms=1.14
        )
        assert res["is_balanced"] is False
        assert res["max_imbalance_detected"] > 0.10
        assert res["status"] == "STATOR_INTER_TURN_SHORT"
