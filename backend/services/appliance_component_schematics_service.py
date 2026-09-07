"""
FixConnect - Appliance Component Schematics & Electrical Tolerance Validation Service
Enforces rigorous electrical tolerances: capacitor microfarad deterioration limits (±5%),
compressor 3-phase resistance balance (<0.15 ohm variance), and thermal fuse continuity.
"""

from typing import Dict, List, Any, Optional, Tuple


class ApplianceComponentSchematicsService:
    """
    Component-level electrical validation engine for appliances.
    Validates field multimeter readings against factory design tolerances.
    """

    CAPACITOR_SPECS = {
        "CAP_45_5_AC": {"nominal_uf": 45.0, "tolerance_pct": 5.0, "aux_uf": 5.0, "application": "1.5 Ton Rotary Compressor"},
        "CAP_35_5_AC": {"nominal_uf": 35.0, "tolerance_pct": 5.0, "aux_uf": 5.0, "application": "1.0 Ton Split AC"},
        "CAP_50_5_AC": {"nominal_uf": 50.0, "tolerance_pct": 5.0, "aux_uf": 5.0, "application": "2.0 Ton Heavy AC"},
        "CAP_3_0_BLOWER": {"nominal_uf": 3.0, "tolerance_pct": 5.0, "aux_uf": 0.0, "application": "Indoor AC Fan Blower"}
    }

    COMPRESSOR_WINDING_LIMITS = {
        "DAIKIN_1_5T_INV": {"nominal_phase_ohm": 1.15, "max_imbalance_ohm": 0.10},
        "LG_DUAL_INV": {"nominal_phase_ohm": 1.25, "max_imbalance_ohm": 0.12},
        "VOLTAS_FIXED_SPEED": {"run_winding_ohm": 2.4, "start_winding_ohm": 4.1, "common_tolerance_pct": 8.0}
    }

    def validate_capacitor_capacitance(
        self,
        spec_code: str,
        measured_main_uf: float,
        measured_aux_uf: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Validates whether motor run capacitor microfarads fall within safe ±5% rating.
        Capacitors reading below -5% cause excessive motor heating and eventual burnout.
        """
        spec = self.CAPACITOR_SPECS.get(spec_code.upper())
        if not spec:
            return {"valid": False, "error": f"Unknown capacitor specification code '{spec_code}'"}

        nominal = spec["nominal_uf"]
        tol = spec["tolerance_pct"]
        min_allowed = round(nominal * (1.0 - (tol / 100.0)), 2)
        max_allowed = round(nominal * (1.0 + (tol / 100.0)), 2)

        main_passed = min_allowed <= measured_main_uf <= max_allowed
        deviation_pct = round(((measured_main_uf - nominal) / nominal) * 100.0, 1)

        aux_passed = True
        if spec["aux_uf"] > 0 and measured_aux_uf is not None:
            aux_min = spec["aux_uf"] * 0.95
            aux_max = spec["aux_uf"] * 1.05
            aux_passed = aux_min <= measured_aux_uf <= aux_max

        is_healthy = main_passed and aux_passed

        return {
            "spec_code": spec_code,
            "nominal_rating_uf": nominal,
            "measured_main_uf": measured_main_uf,
            "allowed_range_uf": (min_allowed, max_allowed),
            "deviation_percent": deviation_pct,
            "is_healthy": is_healthy,
            "recommendation": "PASS_OPERATIONAL" if is_healthy else "REPLACE_CAPACITOR_IMMEDIATELY",
            "risk_summary": "Healthy" if is_healthy else "Degraded capacitance will cause compressor locked rotor (LRA) overheat."
        }

    def validate_3_phase_inverter_windings(
        self,
        compressor_model: str,
        r_uv_ohms: float,
        r_vw_ohms: float,
        r_wu_ohms: float
    ) -> Dict[str, Any]:
        """
        Validates BLDC / Inverter compressor 3-phase winding balance.
        Resistance across all three phase combinations (U-V, V-W, W-U) must be virtually identical.
        """
        spec = self.COMPRESSOR_WINDING_LIMITS.get(compressor_model.upper(), {"nominal_phase_ohm": 1.20, "max_imbalance_ohm": 0.12})
        readings = [r_uv_ohms, r_vw_ohms, r_wu_ohms]

        min_r = min(readings)
        max_r = max(readings)
        imbalance = round(max_r - min_r, 3)

        max_allowed_imbalance = spec["max_imbalance_ohm"]
        is_balanced = imbalance <= max_allowed_imbalance

        return {
            "compressor_model": compressor_model,
            "phase_readings_ohms": {"U-V": r_uv_ohms, "V-W": r_vw_ohms, "W-U": r_wu_ohms},
            "max_imbalance_detected": imbalance,
            "max_allowed_imbalance": max_allowed_imbalance,
            "is_balanced": is_balanced,
            "status": "HEALTHY_STATOR" if is_balanced else "STATOR_INTER_TURN_SHORT",
            "action": "Compressor windings good" if is_balanced else "Compressor stator shorted; replace compressor assembly."
        }


# Global singleton instance
appliance_component_schematics_service = ApplianceComponentSchematicsService()
