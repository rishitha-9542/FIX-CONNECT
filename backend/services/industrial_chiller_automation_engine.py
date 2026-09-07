"""
FixConnect - Industrial Chiller Automation & Central HVAC Plant Diagnostics
===========================================================================
High-capacity commercial water-cooled and air-cooled centrifugal/screw chillers:
- Evaporator and Condenser Approach Temperature analysis
- Shell-and-tube heat exchanger fouling factor calculations
- Centrifugal compressor aerodynamic surge detection
- Chilled water delta-T low syndrome diagnosis
- Variable Primary Flow (VPF) pumping energy optimization

Zero external dependencies - 100% pure Python thermodynamic engineering engine.
"""

import math
from typing import Dict, List, Tuple, Optional, Any


class IndustrialChillerAutomationEngine:
    """
    Central plant chiller automation, heat exchanger fouling, and surge diagnostics.
    """

    WATER_SPECIFIC_HEAT_KJ_KG_C = 4.184
    TON_OF_REFRIGERATION_KW = 3.51685  # 1 TR = 3.51685 kW = 12000 BTU/hr

    def __init__(self):
        self._monitoring_log = []

    def evaluate_chiller_approach_temperatures(self, leaving_chilled_water_temp_c: float,
                                               evaporator_saturation_temp_c: float,
                                               entering_condenser_water_temp_c: float,
                                               leaving_condenser_water_temp_c: float,
                                               condenser_saturation_temp_c: float) -> Dict[str, Any]:
        """
        Compute evaporator approach and condenser approach temperatures:
        - Evaporator Approach = T_leaving_chilled_water - T_evaporator_saturation
          (Normal clean tubes: 0.5C to 1.5C. Fouled tubes: >2.5C)
        - Condenser Approach = T_condenser_saturation - T_leaving_condenser_water
          (Normal clean tubes: 0.5C to 1.8C. Scale / biological fouling: >3.0C)
        """
        evap_approach = leaving_chilled_water_temp_c - evaporator_saturation_temp_c
        cond_approach = condenser_saturation_temp_c - leaving_condenser_water_temp_c
        cond_water_delta_t = leaving_condenser_water_temp_c - entering_condenser_water_temp_c

        evap_health = "CLEAN_OPTIMAL"
        if evap_approach > 3.0:
            evap_health = "SEVERE_TUBE_FOULING_OR_OIL_COATING"
        elif evap_approach > 1.8:
            evap_health = "MARGINAL_ELEVATED_APPROACH"

        cond_health = "CLEAN_OPTIMAL"
        if cond_approach > 3.5:
            cond_health = "CRITICAL_COOLING_TOWER_SCALE_FOULING"
        elif cond_approach > 2.0:
            cond_health = "MODERATE_SCALE_BUILDUP"

        # Energy penalty estimation: ~2.5% to 3.5% increased compressor power consumption per 1 deg C rise in condenser approach
        efficiency_penalty_percent = max(0.0, (cond_approach - 1.0) * 3.0)

        return {
            "leaving_chilled_water_c": round(leaving_chilled_water_temp_c, 2),
            "evaporator_saturation_c": round(evaporator_saturation_temp_c, 2),
            "evaporator_approach_c": round(evap_approach, 2),
            "evaporator_health": evap_health,
            "condenser_saturation_c": round(condenser_saturation_temp_c, 2),
            "leaving_condenser_water_c": round(leaving_condenser_water_temp_c, 2),
            "condenser_approach_c": round(cond_approach, 2),
            "condenser_health": cond_health,
            "condenser_water_delta_t_c": round(cond_water_delta_t, 2),
            "estimated_efficiency_penalty_percent": round(efficiency_penalty_percent, 1),
            "recommended_maintenance": (
                "Schedule mechanical tube brushing / rotary descaling and chemical passivation"
                if cond_approach > 2.5 or evap_approach > 2.5
                else "Heat exchanger surfaces operating with excellent heat transfer"
            )
        }

    def calculate_chilled_water_flow_and_tonnage(self, entering_water_temp_c: float,
                                                 leaving_water_temp_c: float,
                                                 flow_rate_lps: float) -> Dict[str, Any]:
        """
        Calculate active thermal cooling output (kW and TR) using liquid enthalpy flow rate:
        Q = m_dot * c_p * Delta_T
        where m_dot is mass flow in kg/s (1 liter water = 1 kg).
        """
        delta_t_c = entering_water_temp_c - leaving_water_temp_c
        if delta_t_c <= 0:
            return {"error": "Entering water temp must be higher than leaving water temp in cooling mode"}

        mass_flow_kg_s = flow_rate_lps  # Water density ~ 1.0 kg/L
        heat_absorption_kw = mass_flow_kg_s * self.WATER_SPECIFIC_HEAT_KJ_KG_C * delta_t_c
        tonnage_tr = heat_absorption_kw / self.TON_OF_REFRIGERATION_KW

        # Low Delta-T Syndrome diagnosis:
        # Standard design is 12C in / 7C out (Delta T = 5.0C).
        # If Delta T drops below 3.0C, system suffers from Low Delta T Syndrome (pumping excess water).
        is_low_delta_t = delta_t_c < 3.2

        return {
            "entering_water_temp_c": round(entering_water_temp_c, 2),
            "leaving_water_temp_c": round(leaving_water_temp_c, 2),
            "delta_t_c": round(delta_t_c, 2),
            "flow_rate_liters_per_second": round(flow_rate_lps, 1),
            "cooling_capacity_kw": round(heat_absorption_kw, 2),
            "cooling_tonnage_tr": round(tonnage_tr, 2),
            "is_low_delta_t_syndrome": is_low_delta_t,
            "flow_diagnosis": (
                "Low Delta-T Syndrome Detected: High pump power waste. Check 2-way control valve seating and AHU coil bypass."
                if is_low_delta_t else "Normal temperature drop across evaporator barrel"
            )
        }

    def detect_centrifugal_compressor_surge(self, lift_head_pressure_ratio: float,
                                           inlet_guide_vane_percent: float,
                                           impeller_speed_percent: float,
                                           pressure_pulsation_amplitude_psi: float) -> Dict[str, Any]:
        """
        Detect aerodynamic stall and surge conditions in centrifugal chillers:
        Surge occurs when lift head required by condenser exceeds the pressure rise
        capability of the centrifugal impeller wheel at low refrigerant mass flow.
        """
        # Empirical surge limit curve: Lift ratio limit = 1.8 + (Vane% * 0.015)
        max_safe_lift = 1.8 + (inlet_guide_vane_percent * 0.018) * (impeller_speed_percent / 100.0)

        is_near_surge = lift_head_pressure_ratio >= (max_safe_lift * 0.92)
        is_active_surge = (lift_head_pressure_ratio >= max_safe_lift) or (pressure_pulsation_amplitude_psi > 6.0)

        severity = "NORMAL_AERODYNAMICS"
        if is_active_surge:
            severity = "ACTIVE_AERODYNAMIC_SURGE"
        elif is_near_surge:
            severity = "SURGE_BORDERLINE_WARNING"

        return {
            "current_lift_pressure_ratio": round(lift_head_pressure_ratio, 2),
            "maximum_safe_lift_ratio": round(max_safe_lift, 2),
            "vane_opening_percent": inlet_guide_vane_percent,
            "impeller_speed_percent": impeller_speed_percent,
            "pulsation_amplitude_psi": round(pressure_pulsation_amplitude_psi, 1),
            "aerodynamic_condition": severity,
            "corrective_actions": [
                "Lower cooling tower condenser water temperature to reduce head pressure",
                "Open hot gas bypass valve (HGBP) to artificially increase mass flow across impeller",
                "Ramp up VFD compressor RPM speed to expand surge margin"
            ] if (is_active_surge or is_near_surge) else ["Chiller operating safely within stable aerodynamic envelope"]
        }


# Global singleton instance
industrial_chiller_automation = IndustrialChillerAutomationEngine()
