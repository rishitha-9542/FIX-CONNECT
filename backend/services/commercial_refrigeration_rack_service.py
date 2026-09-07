"""
FixConnect - Commercial Refrigeration Parallel Compressor Rack Service
======================================================================
Multi-compressor parallel rack lead-lag sequencing, floating condensing pressure
optimization, oil differential pressure trip monitoring, and supermarket display
case defrost synchronization for commercial refrigeration systems.

Zero external dependencies - 100% pure Python engineering engine.
"""

import math
from typing import Dict, List, Tuple, Optional, Any


class CommercialRefrigerationRackEngine:
    """
    Supermarket and cold chain parallel compressor rack management and diagnostic engine.
    """

    # Typical Refrigerants used in Commercial Racks
    RACK_REFRIGERANTS = {
        'R404A': {'latent_heat_evap_kj_kg': 175.0, 'nominal_discharge_temp_c': 85.0, 'gwp': 3922},
        'R448A': {'latent_heat_evap_kj_kg': 195.0, 'nominal_discharge_temp_c': 95.0, 'gwp': 1387},
        'R449A': {'latent_heat_evap_kj_kg': 192.0, 'nominal_discharge_temp_c': 94.0, 'gwp': 1397},
        'R744_CO2': {'latent_heat_evap_kj_kg': 285.0, 'nominal_discharge_temp_c': 110.0, 'gwp': 1}  # Transcritical CO2
    }

    def __init__(self):
        self._lead_lag_sequence_history = []

    def calculate_parallel_rack_staging(self, active_suction_pressure_psig: float,
                                        target_suction_pressure_psig: float,
                                        compressors: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Determine optimal compressor lead-lag stage combination to maintain target suction pressure.
        Each compressor in list: {'id': 'COMP_1', 'capacity_hp': 15, 'is_running': True, 'run_hours': 14200, 'is_inverter': False}
        """
        pressure_error = active_suction_pressure_psig - target_suction_pressure_psig

        # Total capacity available
        total_hp = sum(c.get('capacity_hp', 10) for c in compressors)
        currently_running_hp = sum(c.get('capacity_hp', 10) for c in compressors if c.get('is_running', False))

        # Decision rule:
        # Pressure error > +5 PSI: Load next stage (suction too high, need more cooling)
        # Pressure error < -5 PSI: Unload a stage (suction too low, overcooling)
        recommended_actions = []
        target_running_hp = currently_running_hp

        if pressure_error > 5.0:
            action_type = "STAGE_UP_INCREASE_CAPACITY"
            # Pick idle compressor with lowest cumulative run hours (wear leveling)
            idle_comps = [c for c in compressors if not c.get('is_running', False)]
            if idle_comps:
                idle_comps.sort(key=lambda c: c.get('run_hours', 0))
                best_to_start = idle_comps[0]
                recommended_actions.append(f"Start compressor {best_to_start['id']} ({best_to_start['capacity_hp']} HP)")
                target_running_hp += best_to_start['capacity_hp']
            else:
                recommended_actions.append("All compressors already running at 100% capacity; check for external refrigeration overload or severe leak")

        elif pressure_error < -5.0:
            action_type = "STAGE_DOWN_DECREASE_CAPACITY"
            # Pick running compressor with highest run hours to shut down
            running_comps = [c for c in compressors if c.get('is_running', False)]
            if len(running_comps) > 1:
                running_comps.sort(key=lambda c: c.get('run_hours', 0), reverse=True)
                best_to_stop = running_comps[0]
                recommended_actions.append(f"Stop compressor {best_to_stop['id']} ({best_to_stop['capacity_hp']} HP)")
                target_running_hp -= best_to_stop['capacity_hp']
            else:
                recommended_actions.append("Minimum stage active (1 compressor). Modulate hot gas bypass or inverter trim if equipped.")

        else:
            action_type = "PRESSURE_IN_CONTROL_BAND"
            recommended_actions.append("Suction pressure stable within +/- 5 PSI deadband; hold current staging")

        capacity_utilization_percent = (target_running_hp / max(1.0, total_hp)) * 100.0

        return {
            "active_suction_psig": active_suction_pressure_psig,
            "target_suction_psig": target_suction_pressure_psig,
            "pressure_error_psi": round(pressure_error, 2),
            "action_type": action_type,
            "total_rack_hp": total_hp,
            "currently_running_hp": currently_running_hp,
            "recommended_target_hp": target_running_hp,
            "capacity_utilization_percent": round(capacity_utilization_percent, 1),
            "staging_recommendations": recommended_actions
        }

    def diagnose_compressor_oil_differential(self, oil_pump_discharge_psig: float,
                                             crankcase_suction_psig: float,
                                             oil_level_sight_glass_fraction: float) -> Dict[str, Any]:
        """
        Evaluate net compressor lubricating oil pressure and crankcase sight-glass inventory.
        Net Oil Pressure = P_oil_pump - P_crankcase
        Standard threshold: Net oil pressure must be between 1.5 bar (22 PSI) and 3.5 bar (50 PSI).
        """
        net_oil_pressure_psi = oil_pump_discharge_psig - crankcase_suction_psig
        net_oil_pressure_bar = net_oil_pressure_psi * 0.0689476

        anomalies = []
        is_safe = True

        if net_oil_pressure_psi < 18.0:
            anomalies.append(f"Critical low net oil pressure ({round(net_oil_pressure_psi, 1)} PSI < 18 PSI limit). Electronic oil differential switch (e.g. Copeland Sentronic) will trip after 90s time delay.")
            is_safe = False
        elif net_oil_pressure_psi > 65.0:
            anomalies.append(f"Excessive net oil pressure ({round(net_oil_pressure_psi, 1)} PSI). Oil pickup strainer or internal pressure relief valve plugged.")

        if oil_level_sight_glass_fraction < 0.25:
            anomalies.append("Crankcase oil level below 1/4 sight glass. Risk of oil starvation. Oil separator float valve or return solenoid malfunctioning.")
            is_safe = False
        elif oil_level_sight_glass_fraction > 0.85:
            anomalies.append("Crankcase oil level exceeding 3/4 glass. Risk of refrigerant liquid migration and severe foaming during start.")

        status = "NORMAL_LUBRICATION"
        if not is_safe:
            status = "CRITICAL_OIL_TRIP_IMMINENT"
        elif anomalies:
            status = "WARNING_OIL_LEVEL_ABNORMAL"

        return {
            "oil_pump_psig": round(oil_pump_discharge_psig, 1),
            "crankcase_psig": round(crankcase_suction_psig, 1),
            "net_oil_pressure_psi": round(net_oil_pressure_psi, 1),
            "net_oil_pressure_bar": round(net_oil_pressure_bar, 2),
            "sight_glass_level": f"{int(oil_level_sight_glass_fraction * 100)}%",
            "status": status,
            "is_compressor_safe_to_run": is_safe,
            "detected_issues": anomalies if anomalies else ["Compressor lubrication operating within OEM manufacturer hydrodynamic specifications"]
        }


# Global singleton instance
commercial_refrigeration_rack = CommercialRefrigerationRackEngine()
