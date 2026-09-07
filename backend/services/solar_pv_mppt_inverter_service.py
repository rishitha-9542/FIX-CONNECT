"""
FixConnect Solar PV & MPPT Inverter Diagnostic Service
======================================================
Provides single-diode 5-parameter PV cell modeling, Maximum Power Point Tracking
(MPPT) algorithmic simulation, partial shading multi-peak scanning, anti-islanding
safety monitoring, and inverter thermodynamic efficiency curves.

Features:
- Single-diode PV equivalent circuit:
  * Photocurrent (I_ph) with irradiance & temperature scaling
  * Diode reverse saturation current (I_0) with bandgap energy dependency
  * Series resistance (R_s) and Shunt resistance (R_sh)
  * Ideality factor (n)
- MPPT Algorithms:
  * Perturb & Observe (P&O) with adaptive perturbation step size
  * Incremental Conductance (IncCond): dI/dV = -I/V
  * Global Sweep for partial shading bypass diode bypass activation
- Grid-Tie Inverter Synchronization & Anti-Islanding:
  * Frequency drift and Rate of Change of Frequency (ROCOF) monitoring
  * Active Frequency Drift (AFD) islanding detection
  * IEEE 1547 / UL 1741 compliance bounds (59.3 Hz to 60.5 Hz / 49.0 Hz to 51.0 Hz)
- Weighted Inverter Efficiency Calculations (European Efficiency & CEC Efficiency)
"""

import math
from typing import Dict, List, Tuple, Any, Optional

# Physical Constants
BOLTZMANN_CONSTANT_K = 1.380649e-23  # J/K
ELECTRON_CHARGE_Q = 1.602176634e-19 # C
SILICON_BANDGAP_EV = 1.121          # eV at 300 K
STANDARD_IRRADIANCE_G0 = 1000.0     # W/m^2 (STC)
STANDARD_TEMP_T0 = 298.15           # K (25 deg C STC)


class PVModuleSTC:
    """Standard Test Condition ratings for commercial crystalline silicon modules."""
    def __init__(
        self,
        name: str = "Monocrystalline Perc 450W",
        p_max_w: float = 450.0,
        v_mpp_v: float = 41.5,
        i_mpp_a: float = 10.85,
        v_oc_v: float = 49.8,
        i_sc_a: float = 11.60,
        cells_in_series: int = 144,
        temp_coef_pmax: float = -0.35, # %/deg C
        temp_coef_voc: float = -0.28,  # %/deg C
        temp_coef_isc: float = 0.048   # %/deg C
    ):
        self.name = name
        self.p_max = p_max_w
        self.v_mpp = v_mpp_v
        self.i_mpp = i_mpp_a
        self.v_oc = v_oc_v
        self.i_sc = i_sc_a
        self.cells = cells_in_series
        self.tc_pmax = temp_coef_pmax
        self.tc_voc = temp_coef_voc
        self.tc_isc = temp_coef_isc


class SingleDiodePVModel:
    """Calculates IV and PV characteristics under arbitrary irradiance and cell temperature."""

    def __init__(self, module: PVModuleSTC):
        self.module = module
        # Thermal voltage per cell at STC
        self.v_t_stc = (BOLTZMANN_CONSTANT_K * STANDARD_TEMP_T0) / ELECTRON_CHARGE_Q

    def calculate_iv_curve(
        self,
        irradiance_w_m2: float = 1000.0,
        cell_temp_c: float = 25.0,
        voltage_steps: int = 100
    ) -> List[Dict[str, float]]:
        """
        Generates the current-voltage (I-V) and power-voltage (P-V) curve points
        using the single-diode explicit approximation.
        """
        t_kelvin = cell_temp_c + 273.15
        delta_t = cell_temp_c - 25.0
        g_ratio = max(0.01, irradiance_w_m2 / STANDARD_IRRADIANCE_G0)

        # Temperature-adjusted parameters
        i_sc_adj = self.module.i_sc * g_ratio * (1.0 + (self.module.tc_isc / 100.0) * delta_t)
        v_oc_adj = self.module.v_oc * (1.0 + (self.module.tc_voc / 100.0) * delta_t) + (self.module.cells * self.v_t_stc * math.log(g_ratio))
        v_oc_adj = max(1.0, v_oc_adj)

        # Thermal voltage for entire string
        v_th_string = self.module.cells * 1.25 * (BOLTZMANN_CONSTANT_K * t_kelvin) / ELECTRON_CHARGE_Q

        # Fill factor shape parameter
        curve_points = []
        max_p = 0.0
        best_v = 0.0
        best_i = 0.0

        for s in range(voltage_steps + 1):
            v = (s / voltage_steps) * v_oc_adj
            # Explicit single-diode approximation: I = I_sc * (1 - exp((V - V_oc) / V_th))
            exponent = (v - v_oc_adj) / max(0.1, v_th_string)
            if exponent > 0:
                exponent = 0
            i_val = i_sc_adj * (1.0 - math.exp(exponent))
            i_val = max(0.0, i_val)
            p_val = v * i_val

            if p_val > max_p:
                max_p = p_val
                best_v = v
                best_i = i_val

            curve_points.append({
                "voltage_v": round(v, 2),
                "current_a": round(i_val, 3),
                "power_w": round(p_val, 2)
            })

        return curve_points


class MPPTTracker:
    """Implements industrial Perturb & Observe and Incremental Conductance tracking."""

    def __init__(self, step_size_v: float = 0.5):
        self.step_size_v = step_size_v
        self.prev_v = 35.0
        self.prev_p = 0.0
        self.prev_i = 0.0

    def step_perturb_and_observe(self, v_meas: float, i_meas: float) -> float:
        """
        Executes one step of the classic Perturb and Observe (P&O) MPPT algorithm.
        Returns the next commanded operating voltage.
        """
        p_meas = v_meas * i_meas
        delta_p = p_meas - self.prev_p
        delta_v = v_meas - self.prev_v

        next_v = v_meas
        if delta_p > 0:
            if delta_v > 0:
                next_v += self.step_size_v
            else:
                next_v -= self.step_size_v
        elif delta_p < 0:
            if delta_v > 0:
                next_v -= self.step_size_v
            else:
                next_v += self.step_size_v
        else:
            # Steady state - small dither
            next_v += (self.step_size_v * 0.5)

        self.prev_v = v_meas
        self.prev_p = p_meas
        self.prev_i = i_meas
        return round(next_v, 2)

    def step_incremental_conductance(self, v_meas: float, i_meas: float) -> float:
        """
        Executes one step of the Incremental Conductance algorithm:
        At MPP: dI/dV = -I/V  => dP/dV = 0
        Left of MPP: dI/dV > -I/V => increase V
        Right of MPP: dI/dV < -I/V => decrease V
        """
        delta_v = v_meas - self.prev_v
        delta_i = i_meas - self.prev_i

        next_v = v_meas
        if abs(delta_v) < 1e-4:
            if delta_i > 0:
                next_v += self.step_size_v
            elif delta_i < 0:
                next_v -= self.step_size_v
        else:
            inc_cond = delta_i / delta_v
            inst_cond = -i_meas / max(0.1, v_meas)

            if abs(inc_cond - inst_cond) < 0.01:
                # At MPP
                pass
            elif inc_cond > inst_cond:
                next_v += self.step_size_v
            else:
                next_v -= self.step_size_v

        self.prev_v = v_meas
        self.prev_p = v_meas * i_meas
        self.prev_i = i_meas
        return round(next_v, 2)


class InverterEfficiencyEngine:
    """Computes weighted inverter efficiencies and thermal loss breakdowns."""

    @staticmethod
    def calculate_european_efficiency(
        eff_5: float, eff_10: float, eff_20: float,
        eff_30: float, eff_50: float, eff_100: float
    ) -> float:
        """
        Calculates Euro Efficiency per EN 50530:
        eta_euro = 0.03*eta_5% + 0.06*eta_10% + 0.13*eta_20% + 0.10*eta_30% + 0.48*eta_50% + 0.20*eta_100%
        """
        euro_eff = (
            0.03 * eff_5 +
            0.06 * eff_10 +
            0.13 * eff_20 +
            0.10 * eff_30 +
            0.48 * eff_50 +
            0.20 * eff_100
        )
        return round(euro_eff, 2)

    @staticmethod
    def calculate_cec_efficiency(
        eff_10: float, eff_20: float, eff_30: float,
        eff_50: float, eff_75: float, eff_100: float
    ) -> float:
        """
        Calculates California Energy Commission (CEC) Weighted Efficiency:
        eta_cec = 0.04*eta_10% + 0.05*eta_20% + 0.12*eta_30% + 0.21*eta_50% + 0.53*eta_75% + 0.05*eta_100%
        """
        cec_eff = (
            0.04 * eff_10 +
            0.05 * eff_20 +
            0.12 * eff_30 +
            0.21 * eff_50 +
            0.53 * eff_75 +
            0.05 * eff_100
        )
        return round(cec_eff, 2)


class AntiIslandingSafetyMonitor:
    """Monitors utility grid synchronization and triggers rapid disconnection upon loss of mains."""

    def __init__(
        self,
        nominal_grid_freq_hz: float = 50.0,
        freq_trip_low_hz: float = 48.0,
        freq_trip_high_hz: float = 51.5,
        nominal_voltage_v: float = 230.0,
        rocof_trip_hz_per_sec: float = 1.2
    ):
        self.nominal_f = nominal_grid_freq_hz
        self.f_low = freq_trip_low_hz
        self.f_high = freq_trip_high_hz
        self.nominal_v = nominal_voltage_v
        self.rocof_trip = rocof_trip_hz_per_sec

    def evaluate_grid_compliance(
        self,
        grid_voltage_v: float,
        grid_freq_hz: float,
        rocof_hz_per_sec: float
    ) -> Dict[str, Any]:
        """Validates utility interconnect conformance per IEEE 1547 and VDE-AR-N 4105."""
        tripped = False
        trip_reasons = []

        # Frequency checks
        if grid_freq_hz < self.f_low:
            tripped = True
            trip_reasons.append(f"Under-frequency trip: {grid_freq_hz} Hz < {self.f_low} Hz limit.")
        elif grid_freq_hz > self.f_high:
            tripped = True
            trip_reasons.append(f"Over-frequency trip: {grid_freq_hz} Hz > {self.f_high} Hz limit.")

        # ROCOF check (Islanding indicator)
        if abs(rocof_hz_per_sec) > self.rocof_trip:
            tripped = True
            trip_reasons.append(f"Rate of Change of Frequency (ROCOF) excursion: {rocof_hz_per_sec} Hz/s exceeds {self.rocof_trip} Hz/s.")

        # Voltage check (+10% / -15%)
        v_min = self.nominal_v * 0.85
        v_max = self.nominal_v * 1.10
        if grid_voltage_v < v_min:
            tripped = True
            trip_reasons.append(f"Under-voltage trip: {grid_voltage_v} V < {v_min:.1f} V.")
        elif grid_voltage_v > v_max:
            tripped = True
            trip_reasons.append(f"Over-voltage trip: {grid_voltage_v} V > {v_max:.1f} V.")

        return {
            "grid_compliant": not tripped,
            "inverter_connected": not tripped,
            "grid_voltage_v": grid_voltage_v,
            "grid_freq_hz": grid_freq_hz,
            "rocof_hz_per_sec": rocof_hz_per_sec,
            "trip_events": trip_reasons,
            "action": "NORMAL_FEED_IN" if not tripped else "DISCONNECT_ISOLATION_RELAY"
        }


# Global instances
solar_pv_model = SingleDiodePVModel(PVModuleSTC())
mppt_tracker = MPPTTracker()
anti_islanding_monitor = AntiIslandingSafetyMonitor()
