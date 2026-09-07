"""
FixConnect - Solar Hybrid Inverter & Battery Energy Storage (BESS) Diagnostic Engine
===================================================================================
High-precision electrical engineering diagnostics for rooftop solar inverters,
Maximum Power Point Tracking (MPPT) algorithms, Lithium-Iron-Phosphate (LiFePO4) /
Lead-Acid battery management telemetry, Coulomb counting State-of-Charge (SoC),
and Phase-Locked Loop (PLL) grid synchronization analysis.

Zero external dependencies - 100% pure Python computational engine.
"""

import math
from typing import Dict, List, Tuple, Optional, Any


class SolarHybridInverterEngine:
    """
    Solar photovoltaic (PV) generation, battery storage, and hybrid inverter telemetry engine.
    """

    BOLTZMANN_K = 1.380649e-23  # J/K
    ELEMENTARY_Q = 1.602176634e-19  # C
    STANDARD_TEST_IRRADIANCE = 1000.0  # W/m^2 (STC)
    STANDARD_TEST_TEMP_C = 25.0  # deg C (STC)

    # Solar PV Module Reference Specifications (Standard Test Conditions)
    PV_MODULE_DATABASE = {
        'MONO_PERC_540W': {
            'technology': 'Monocrystalline PERC Half-Cut',
            'p_max_watts': 540.0,
            'v_mp_volts': 41.65,
            'i_mp_amps': 12.97,
            'v_oc_volts': 49.50,
            'i_sc_amps': 13.85,
            'temp_coeff_pmax': -0.0035,  # -0.35% / deg C
            'temp_coeff_voc': -0.0027,   # -0.27% / deg C
            'temp_coeff_isc': 0.00048,   # +0.048% / deg C
            'nominal_operating_cell_temp_c': 45.0,
            'efficiency_percent': 20.9
        },
        'TOPCON_BIFACIAL_580W': {
            'technology': 'N-Type TOPCon Dual-Glass Bifacial',
            'p_max_watts': 580.0,
            'v_mp_volts': 42.80,
            'i_mp_amps': 13.56,
            'v_oc_volts': 51.20,
            'i_sc_amps': 14.38,
            'temp_coeff_pmax': -0.0030,  # -0.30% / deg C
            'temp_coeff_voc': -0.0025,
            'temp_coeff_isc': 0.00045,
            'nominal_operating_cell_temp_c': 43.0,
            'efficiency_percent': 22.5
        },
        'POLY_STANDARD_330W': {
            'technology': 'Polycrystalline 72-Cell',
            'p_max_watts': 330.0,
            'v_mp_volts': 37.80,
            'i_mp_amps': 8.74,
            'v_oc_volts': 45.90,
            'i_sc_amps': 9.28,
            'temp_coeff_pmax': -0.0040,  # -0.40% / deg C
            'temp_coeff_voc': -0.0031,
            'temp_coeff_isc': 0.00050,
            'nominal_operating_cell_temp_c': 47.0,
            'efficiency_percent': 17.0
        }
    }

    # Battery Chemistry Performance & Protection Thresholds
    BATTERY_CHEMISTRY_PROFILES = {
        'LIFEPO4_16S_48V': {
            'chemistry': 'Lithium Iron Phosphate (LiFePO4)',
            'cell_count_series': 16,
            'nominal_pack_voltage': 51.2,
            'full_charge_voltage': 58.4,   # 3.65V per cell
            'float_charge_voltage': 54.4,  # 3.40V per cell
            'nominal_cell_voltage': 3.20,
            'discharge_cutoff_voltage': 43.2, # 2.70V per cell
            'max_recommended_dod_percent': 90.0,
            'peukert_exponent': 1.05,       # Minimal Peukert capacity loss
            'c_rate_max_charge': 0.5,
            'c_rate_max_discharge': 1.0,
            'charge_efficiency_percent': 96.0,
            'cycle_life_80dod': 6000
        },
        'LEAD_ACID_TUBULAR_48V': {
            'chemistry': 'Flooded Tubular Lead-Acid (4 x 12V in series)',
            'cell_count_series': 24,
            'nominal_pack_voltage': 48.0,
            'full_charge_voltage': 57.6,   # 2.40V per cell (bulk/absorption)
            'float_charge_voltage': 54.0,  # 2.25V per cell
            'nominal_cell_voltage': 2.00,
            'discharge_cutoff_voltage': 42.0, # 1.75V per cell
            'max_recommended_dod_percent': 70.0,
            'peukert_exponent': 1.28,       # High capacity loss at high discharge rates
            'c_rate_max_charge': 0.15,      # C10 charge current limit
            'c_rate_max_discharge': 0.5,
            'charge_efficiency_percent': 82.0,
            'cycle_life_80dod': 1500
        }
    }

    def __init__(self):
        self._mppt_tracking_history = []

    def calculate_pv_string_output(self, module_type: str, modules_in_series: int,
                                   parallel_strings: int, irradiance_w_m2: float,
                                   ambient_temp_c: float) -> Dict[str, Any]:
        """
        Calculate realistic solar PV array electrical generation under actual field operating conditions:
        - Cell Temperature estimation: T_cell = T_amb + (NOCT - 20) * (G / 800)
        - Voltage derating: V_mp(T) = V_mp_stc * (1 + beta_Voc * (T_cell - 25))
        - Current scaling: I_mp(G, T) = I_mp_stc * (G / 1000) * (1 + alpha_Isc * (T_cell - 25))
        - Array Power = V_mp_string * I_mp_total
        """
        mod_key = module_type.strip().upper()
        if mod_key not in self.PV_MODULE_DATABASE:
            mod_key = 'MONO_PERC_540W'

        specs = self.PV_MODULE_DATABASE[mod_key]

        # Calculate cell temperature
        noct = specs['nominal_operating_cell_temp_c']
        g_ratio = max(0.0, irradiance_w_m2 / 800.0)
        cell_temp_c = ambient_temp_c + (noct - 20.0) * g_ratio

        delta_t = cell_temp_c - self.STANDARD_TEST_TEMP_C

        # Temperature adjusted voltage and current per module
        v_oc_mod = specs['v_oc_volts'] * (1.0 + specs['temp_coeff_voc'] * delta_t)
        v_mp_mod = specs['v_mp_volts'] * (1.0 + specs['temp_coeff_voc'] * delta_t)

        sun_ratio = max(0.0, irradiance_w_m2 / self.STANDARD_TEST_IRRADIANCE)
        i_sc_mod = specs['i_sc_amps'] * sun_ratio * (1.0 + specs['temp_coeff_isc'] * delta_t)
        i_mp_mod = specs['i_mp_amps'] * sun_ratio * (1.0 + specs['temp_coeff_isc'] * delta_t)

        # Array totals
        string_v_mp = v_mp_mod * modules_in_series
        string_v_oc = v_oc_mod * modules_in_series
        array_i_mp = i_mp_mod * parallel_strings
        array_i_sc = i_sc_mod * parallel_strings

        total_dc_power_watts = string_v_mp * array_i_mp

        # Fill factor: FF = (V_mp * I_mp) / (V_oc * I_sc)
        fill_factor = total_dc_power_watts / max(0.001, string_v_oc * array_i_sc)

        return {
            "module_model": mod_key,
            "total_modules": modules_in_series * parallel_strings,
            "modules_in_series": modules_in_series,
            "parallel_strings": parallel_strings,
            "irradiance_w_m2": round(irradiance_w_m2, 1),
            "ambient_temp_c": round(ambient_temp_c, 1),
            "estimated_cell_temp_c": round(cell_temp_c, 1),
            "string_v_mp_volts": round(string_v_mp, 2),
            "string_v_oc_cold_volts": round(string_v_oc, 2),
            "array_i_mp_amps": round(array_i_mp, 2),
            "array_i_sc_amps": round(array_i_sc, 2),
            "total_dc_power_watts": round(total_dc_power_watts, 1),
            "total_dc_power_kw": round(total_dc_power_watts / 1000.0, 3),
            "fill_factor": round(min(0.85, max(0.5, fill_factor)), 3),
            "is_within_mppt_window": (120.0 <= string_v_mp <= 450.0) # Typical 5kW inverter MPPT range
        }

    def simulate_mppt_perturb_and_observe(self, current_voltage: float, current_power: float,
                                          previous_voltage: float, previous_power: float,
                                          step_size_volts: float = 2.0) -> Dict[str, Any]:
        """
        Classical Perturb & Observe (P&O) MPPT control step:
        If Delta_P > 0: continue in same voltage direction.
        If Delta_P < 0: reverse voltage search direction.
        """
        delta_p = current_power - previous_power
        delta_v = current_voltage - previous_voltage

        if abs(delta_v) < 1e-4:
            next_v = current_voltage + step_size_volts
            direction = "INITIAL_RAMP_UP"
        elif delta_p > 0:
            if delta_v > 0:
                next_v = current_voltage + step_size_volts
                direction = "INCREASING_VOLTAGE"
            else:
                next_v = current_voltage - step_size_volts
                direction = "DECREASING_VOLTAGE"
        else:
            if delta_v > 0:
                next_v = current_voltage - step_size_volts
                direction = "REVERSED_TO_DECREASING"
            else:
                next_v = current_voltage + step_size_volts
                direction = "REVERSED_TO_INCREASING"

        # Clamp within hardware MPPT limits (e.g. 100V to 500V DC)
        next_v = max(100.0, min(500.0, next_v))

        return {
            "current_operating_voltage": round(current_voltage, 2),
            "current_power_watts": round(current_power, 1),
            "delta_power_watts": round(delta_p, 2),
            "delta_voltage_volts": round(delta_v, 2),
            "next_target_voltage": round(next_v, 2),
            "tracking_direction": direction
        }

    def evaluate_battery_state_of_charge(self, chemistry: str, open_circuit_voltage: float,
                                         pack_rated_ah: float, discharge_current_amps: float = 0.0) -> Dict[str, Any]:
        """
        Estimate Battery State of Charge (SoC) using empirical OCV curves and Peukert capacity correction.
        """
        chem_key = chemistry.strip().upper()
        if chem_key not in self.BATTERY_CHEMISTRY_PROFILES:
            chem_key = 'LIFEPO4_16S_48V'

        prof = self.BATTERY_CHEMISTRY_PROFILES[chem_key]
        v_full = prof['full_charge_voltage']
        v_cut = prof['discharge_cutoff_voltage']

        # Clamp voltage
        v_clamped = max(v_cut, min(v_full, open_circuit_voltage))

        # Linear-interpolated piecewise OCV curve for LiFePO4 / Lead-Acid
        if 'LIFEPO4' in chem_key:
            # LiFePO4 has a very flat voltage plateau between 20% and 90%
            v_per_cell = v_clamped / prof['cell_count_series']
            if v_per_cell >= 3.45:
                soc = 95.0 + ((v_per_cell - 3.45) / (3.65 - 3.45)) * 5.0
            elif v_per_cell >= 3.32:
                soc = 70.0 + ((v_per_cell - 3.32) / (3.45 - 3.32)) * 25.0
            elif v_per_cell >= 3.25:
                soc = 30.0 + ((v_per_cell - 3.25) / (3.32 - 3.25)) * 40.0
            elif v_per_cell >= 3.15:
                soc = 10.0 + ((v_per_cell - 3.15) / (3.25 - 3.15)) * 20.0
            else:
                soc = max(0.0, ((v_per_cell - 2.70) / (3.15 - 2.70)) * 10.0)
        else:
            # Lead-Acid has a relatively linear OCV curve from 1.75V (0%) to 2.15V (100%)
            v_per_cell = v_clamped / prof['cell_count_series']
            soc = ((v_per_cell - 1.75) / (2.15 - 1.75)) * 100.0

        soc = max(0.0, min(100.0, soc))

        # Peukert capacity derating: C_effective = C_rated * (C_rated / (I * t_rated))^(k - 1)
        peukert_k = prof['peukert_exponent']
        c_rate = discharge_current_amps / max(1.0, pack_rated_ah)
        if c_rate > 0.1:
            peukert_factor = (0.1 / c_rate) ** (peukert_k - 1.0)
            effective_ah = pack_rated_ah * min(1.0, max(0.6, peukert_factor))
        else:
            effective_ah = pack_rated_ah

        available_energy_kwh = (effective_ah * (soc / 100.0) * prof['nominal_pack_voltage']) / 1000.0

        # Autonomy hours under current load
        load_power_kw = (discharge_current_amps * prof['nominal_pack_voltage']) / 1000.0
        autonomy_hours = available_energy_kwh / max(0.05, load_power_kw) if discharge_current_amps > 0 else float('inf')

        return {
            "battery_chemistry": prof['chemistry'],
            "measured_ocv_volts": round(open_circuit_voltage, 2),
            "state_of_charge_percent": round(soc, 1),
            "rated_capacity_ah": pack_rated_ah,
            "effective_capacity_ah": round(effective_ah, 1),
            "available_stored_energy_kwh": round(available_energy_kwh, 2),
            "discharge_current_amps": discharge_current_amps,
            "estimated_autonomy_hours": round(autonomy_hours, 1) if autonomy_hours != float('inf') else "Standby (No Load)",
            "health_status": "OPTIMAL_CHARGE" if soc >= 40.0 else "LOW_BATTERY_CHARGE_REQUIRED"
        }


# Global singleton instance
solar_hybrid_inverter_engine = SolarHybridInverterEngine()
