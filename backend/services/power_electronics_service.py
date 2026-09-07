"""
FixConnect - Power Electronics Diagnostic Service
=================================================
High-precision electrical engineering diagnostics, inverter switching analysis,
IGBT/MOSFET thermal profiling, SMPS (Switched-Mode Power Supply) fault isolation,
and Brushless DC (BLDC) motor commutation telemetry for home and industrial appliances.

Zero external third-party dependencies - pure Python computational engine.
"""

import math
import time
from typing import Dict, List, Tuple, Optional, Any


class PowerElectronicsEngine:
    """
    Mathematical and empirical modeling engine for power electronics systems:
    - Variable Frequency Drives (VFD) in Inverter ACs and Washing Machines
    - Switch-Mode Power Supply (SMPS) PWM controllers and flyback transformers
    - BLDC / PMSM Field-Oriented Control (FOC) electrical anomalies
    - Inductive surge protection and line filter attenuation
    """

    # Physical Constants
    BOLTZMANN_CONSTANT = 1.380649e-23  # J/K
    ELEMENTARY_CHARGE = 1.602176634e-19  # Coulombs
    COPPER_TEMP_COEFF = 0.00393  # per deg C at 20C
    SILICON_BANDGAP = 1.12  # eV at 300K

    # Semiconductor Standard Reference Characteristics
    SEMICONDUCTOR_TYPES = {
        'IGBT_600V_30A': {
            'v_ce_sat_nominal': 1.65,      # Volts
            'v_th_gate': 5.5,               # Volts
            't_rise_ns': 45.0,              # Nanoseconds
            't_fall_ns': 90.0,              # Nanoseconds
            'r_th_junction_case': 0.85,     # K/W
            'max_junction_temp_c': 175.0,   # deg C
            'reverse_leakage_ua': 10.0,     # microAmps
            'gate_capacitance_pf': 2200.0,  # pF
        },
        'MOSFET_SUPERJUNCTION_650V': {
            'r_ds_on_25c': 0.099,           # Ohms
            'r_ds_on_150c': 0.220,          # Ohms
            'v_th_gate': 3.5,               # Volts
            'q_gate_nc': 48.0,              # nC
            't_rise_ns': 22.0,              # Nanoseconds
            't_fall_ns': 38.0,              # Nanoseconds
            'r_th_junction_case': 0.62,     # K/W
            'max_junction_temp_c': 150.0,   # deg C
        },
        'SCHOTTKY_DIODE_100V_20A': {
            'v_forward_nominal': 0.55,      # Volts at rated current
            'r_th_junction_case': 1.2,      # K/W
            'reverse_recovery_ns': 15.0,    # Nanoseconds
            'max_junction_temp_c': 150.0,   # deg C
        },
        'IPM_INTEGRATED_POWER_MODULE_3PHASE': {
            'v_dc_bus_rated': 450.0,        # Volts DC
            'i_out_nominal': 15.0,          # Amps RMS
            'dead_time_min_us': 1.5,        # Microseconds
            'bootstrap_diode_drop': 0.7,    # Volts
            'under_voltage_lockout': 12.0,  # Volts
            'over_temp_shutdown_c': 125.0,  # deg C
        }
    }

    # Error code knowledge base mapped to circuit anomalies
    CIRCUIT_FAULT_MAPPINGS = {
        'E1_OVERVOLTAGE_DC_BUS': {
            'circuit_block': 'PFC_BOOST_CONVERTER',
            'probable_causes': [
                'Regenerative braking energy absorption resistor open-circuit',
                'PFC boost diode shorted or high-leakage',
                'Mains supply surge exceeding 285V AC RMS',
                'DC bus voltage feedback divider resistor drift'
            ],
            'actionable_test_steps': [
                'Measure AC mains input across Line-Neutral with DMM (True RMS)',
                'Measure high-voltage DC bus across electrolytic reservoir capacitors',
                'Test braking chopper transistor collector-emitter resistance',
                'Inspect 1M-ohm precision sense resistors for impedance deviation'
            ]
        },
        'E2_UNDERVOLTAGE_DC_BUS': {
            'circuit_block': 'BRIDGE_RECTIFIER_INRUSH',
            'probable_causes': [
                'Inrush limiting NTC thermistor failed open',
                'Soft-start bypass relay contacts pitted or welded open',
                'Bridge rectifier diode open-circuit',
                'Mains sag below 160V AC RMS'
            ],
            'actionable_test_steps': [
                'Measure cold resistance of NTC thermistor (nominal 5-10 Ohms at 25C)',
                'Energize coil of pre-charge relay and check contact continuity',
                'Perform diode test across all 4 legs of bridge rectifier',
                'Verify DC ripple does not exceed 10% under load'
            ]
        },
        'E3_IPM_HARDWARE_OVERCURRENT': {
            'circuit_block': 'INVERTER_BRIDGE_GATE_DRIVE',
            'probable_causes': [
                'BLDC/PMSM stator winding phase-to-phase or phase-to-ground short',
                'Low-side shunt current sense resistor burned open',
                'Dead-time violation causing shoot-through (cross-conduction)',
                'Gate driver optocoupler high-frequency propagation delay skew'
            ],
            'actionable_test_steps': [
                'Disconnect motor and measure winding resistance across U-V, V-W, W-U (must match within 2%)',
                'Perform Megohmmeter insulation resistance test at 500V DC (must exceed 5 MegaOhms)',
                'Inspect SMD current sense shunt (e.g. 0.02 Ohm 3W resistor)',
                'Check gate driver supply rails (typically +15V Vcc) for droop'
            ]
        },
        'E4_IPM_OVERTEMPERATURE': {
            'circuit_block': 'THERMAL_DISSIPATION_HEATSINK',
            'probable_causes': [
                'Dry or dried-out silicone thermal interface compound',
                'PWM cooling fan tachometer locked or bearings seized',
                'Inadequate heatsink clamping torque',
                'Cabinet airflow recirculation and dust buildup'
            ],
            'actionable_test_steps': [
                'Remove heatsink and inspect thermal paste coverage percentage',
                'Apply 12V DC directly to fan header to verify full RPM spin',
                'Verify NTC thermistor embedded in IPM baseplate reads ~10k at 25C',
                'Clean aluminum heatsink fins with high-pressure dry air'
            ]
        },
        'E5_COMMUTATION_SENSOR_FAILURE': {
            'circuit_block': 'HALL_ENCODER_SUBSYSTEM',
            'probable_causes': [
                'Hall sensor IC latching failure on motor PCB',
                'Hall sensor 5V DC pull-up resistor missing or open',
                'Mechanical rotor position alignment ring shifted',
                'Moisture corrosion in motor harness connector'
            ],
            'actionable_test_steps': [
                'Probe Hall outputs HU, HV, HW while slowly rotating motor rotor by hand',
                'Confirm clear 0V to 5V digital logic square wave transitions with 120 deg phase shift',
                'Check 5V DC Vcc and Ground reference on sensor harness pins',
                'Clean terminal contacts with isopropyl alcohol'
            ]
        },
        'E6_SMPS_SECONDARY_RAIL_DROOP': {
            'circuit_block': 'AUXILIARY_POWER_SUPPLY',
            'probable_causes': [
                'High-ESR dried-up secondary filter electrolytic capacitors',
                'Optocoupler (PC817) phototransistor CTR degradation',
                'TL431 precision shunt reference feedback resistor shift',
                'Snubber network diode/resistor/capacitor degradation'
            ],
            'actionable_test_steps': [
                'Measure ESR of +12V, +5V, +3.3V filter caps using in-circuit ESR meter',
                'Verify TL431 reference pin voltage matches 2.495V +/- 1%',
                'Check primary clamp snubber diode reverse breakdown leakage',
                'Verify PWM switching frequency stability on primary drain pin'
            ]
        }
    }

    def __init__(self):
        """Initialize the diagnostic power electronics computational engine."""
        self._execution_history = []

    def calculate_dc_bus_voltage(self, ac_rms_voltage: float, load_current_amps: float,
                                 filter_capacitance_uf: float, line_frequency_hz: float = 50.0) -> Dict[str, Any]:
        """
        Calculate realistic DC bus voltage after full-wave rectification and capacitor filtering.

        Mathematical formulations:
        V_peak = sqrt(2) * V_ac_rms - 2 * V_diode_drop
        Delta_V_ripple = I_load / (2 * f_line * C_filter)
        V_dc_avg = V_peak - (Delta_V_ripple / 2)
        Ripple_Percentage = (Delta_V_ripple / V_dc_avg) * 100
        """
        if ac_rms_voltage <= 0:
            return {"error": "AC RMS voltage must be greater than zero"}
        if filter_capacitance_uf <= 0:
            return {"error": "Filter capacitance must be greater than zero"}

        v_diode_drop = 0.85  # Silicon rectifier bridge drop per diode
        total_rectifier_drop = 2.0 * v_diode_drop

        v_peak = (math.sqrt(2.0) * ac_rms_voltage) - total_rectifier_drop

        # Convert uF to Farads
        capacitance_farads = filter_capacitance_uf * 1e-6
        rectified_frequency = 2.0 * line_frequency_hz  # Full wave rectification doubles frequency

        # Peak-to-peak ripple voltage
        v_ripple_pp = load_current_amps / (rectified_frequency * capacitance_farads)

        # Ensure ripple does not exceed peak voltage mathematically
        v_ripple_pp = min(v_ripple_pp, v_peak)

        v_dc_average = v_peak - (v_ripple_pp / 2.0)
        v_dc_minimum = v_peak - v_ripple_pp

        ripple_factor = (v_ripple_pp / (2.0 * math.sqrt(3.0))) / max(v_dc_average, 1e-6)
        ripple_percentage = (v_ripple_pp / max(v_dc_average, 1e-6)) * 100.0

        is_acceptable = ripple_percentage <= 8.0 and v_dc_average >= 200.0
        health_assessment = "EXCELLENT"
        if ripple_percentage > 15.0:
            health_assessment = "CRITICAL_CAPACITOR_DRYOUT_HIGH_ESR"
        elif ripple_percentage > 8.0:
            health_assessment = "MARGINAL_DEGRADED_RIPPLE"

        return {
            "input_ac_rms": round(ac_rms_voltage, 2),
            "load_current_amps": round(load_current_amps, 2),
            "capacitance_uf": round(filter_capacitance_uf, 1),
            "v_peak": round(v_peak, 2),
            "v_dc_average": round(v_dc_average, 2),
            "v_dc_min": round(v_dc_minimum, 2),
            "v_ripple_peak_to_peak": round(v_ripple_pp, 2),
            "ripple_percentage": round(ripple_percentage, 2),
            "ripple_factor": round(ripple_factor, 4),
            "is_acceptable": is_acceptable,
            "health_assessment": health_assessment,
            "recommended_action": "Replace DC bus electrolytic capacitors" if ripple_percentage > 10.0 else "Normal operation"
        }

    def evaluate_inverter_losses_and_thermals(self, device_type: str, switching_frequency_khz: float,
                                              rms_phase_current: float, duty_cycle: float,
                                              ambient_temp_c: float, heatsink_r_th: float) -> Dict[str, Any]:
        """
        Evaluate conduction and switching losses for 3-phase inverter bridge IGBTs/MOSFETs.
        Computes total heat generation and predicted semiconductor junction temperature.

        Formulas:
        P_cond = I_rms^2 * R_ds_on (or V_ce_sat * I_avg + I_rms^2 * r_ce)
        P_sw = f_sw * (E_on + E_off) or f_sw * 0.5 * V_bus * I_peak * (t_rise + t_fall)
        T_junction = T_ambient + P_total * (R_th_jc + R_th_cs + R_th_sa)
        """
        if device_type not in self.SEMICONDUCTOR_TYPES:
            device_type = 'IGBT_600V_30A'

        params = self.SEMICONDUCTOR_TYPES[device_type]
        f_sw_hz = switching_frequency_khz * 1000.0
        v_dc_bus = 320.0  # Nominal rectified 230V mains

        # Peak current under sinusoidal modulation
        i_peak = rms_phase_current * math.sqrt(2.0)

        # Conduction loss calculation
        if 'v_ce_sat_nominal' in params:
            # IGBT model
            v_sat = params['v_ce_sat_nominal']
            p_cond_per_switch = (v_sat * (i_peak / math.pi) * duty_cycle) + (0.04 * (i_peak ** 2) / 8.0)
        else:
            # MOSFET model
            # Account for temperature coefficient on R_ds_on
            temp_mult = 1.0 + (ambient_temp_c - 25.0) * 0.005
            r_ds = params.get('r_ds_on_25c', 0.1) * temp_mult
            p_cond_per_switch = (rms_phase_current ** 2) * r_ds * duty_cycle

        # Switching loss calculation
        t_rise = params.get('t_rise_ns', 45.0) * 1e-9
        t_fall = params.get('t_fall_ns', 90.0) * 1e-9
        e_sw_per_cycle = 0.5 * v_dc_bus * (i_peak / 2.0) * (t_rise + t_fall)
        p_sw_per_switch = f_sw_hz * e_sw_per_cycle

        total_loss_per_switch = p_cond_per_switch + p_sw_per_switch

        # 6 switches in a 3-phase bridge inverter
        num_switches = 6
        total_bridge_power_watts = total_loss_per_switch * num_switches

        # Thermal network: R_th_total = R_th_jc + R_th_interface + R_th_heatsink
        r_th_jc = params.get('r_th_junction_case', 0.8)
        r_th_interface = 0.35  # Thermal pad or grease resistance
        r_th_heatsink = heatsink_r_th

        # Temperature rise across heatsink
        t_heatsink = ambient_temp_c + (total_bridge_power_watts * r_th_heatsink)
        # Temperature rise of individual junction
        t_junction = t_heatsink + (total_loss_per_switch * (r_th_jc + r_th_interface))

        max_allowed_t = params.get('max_junction_temp_c', 150.0)
        thermal_headroom = max_allowed_t - t_junction
        safe_operation = thermal_headroom >= 25.0

        return {
            "device_model": device_type,
            "switching_freq_khz": switching_frequency_khz,
            "rms_current_amps": rms_phase_current,
            "p_conduction_per_switch_w": round(p_cond_per_switch, 2),
            "p_switching_per_switch_w": round(p_sw_per_switch, 2),
            "p_total_per_switch_w": round(total_loss_per_switch, 2),
            "p_total_inverter_bridge_w": round(total_bridge_power_watts, 2),
            "heatsink_temp_c": round(t_heatsink, 1),
            "junction_temp_c": round(t_junction, 1),
            "max_rated_temp_c": max_allowed_t,
            "thermal_headroom_c": round(thermal_headroom, 1),
            "is_thermally_safe": safe_operation,
            "fan_speed_required_percent": min(100, max(20, int((t_junction / max_allowed_t) * 110)))
        }

    def diagnose_smps_pwm_telemetry(self, feedback_voltage_pin: float, vcc_rail_voltage: float,
                                    drain_peak_voltage: float, opto_emitter_voltage: float) -> Dict[str, Any]:
        """
        Diagnose Switched-Mode Power Supply (SMPS) secondary droop, feedback oscillation,
        and primary snubber health.

        Standard Operating Ranges:
        - Vcc Rail: 12.0V - 18.0V (UVLO is typically 8.5V - 10.0V)
        - Feedback Pin: 1.5V - 3.5V (Saturation is >4.5V, Low threshold is <1.0V)
        - Optocoupler Emitter: 0.8V - 2.5V
        - Drain Peak Voltage: < 550V for a 650V rated MOSFET on 230V AC
        """
        anomalies = []
        severity = "NORMAL"

        # Check Vcc auxiliary winding rail
        if vcc_rail_voltage < 9.0:
            anomalies.append("Vcc below Under-Voltage Lockout (UVLO). Controller will enter hiccup mode restart loop.")
            severity = "CRITICAL"
        elif vcc_rail_voltage > 22.0:
            anomalies.append("Vcc exceeds overvoltage protection clamping threshold. Auxiliary diode or reservoir cap damaged.")
            severity = "CRITICAL"

        # Check Feedback (FB) pin
        if feedback_voltage_pin > 4.5:
            anomalies.append("FB pin saturated high. Indicates open loop: optocoupler failure or secondary over-current shutdown.")
            severity = "CRITICAL"
        elif feedback_voltage_pin < 0.8:
            anomalies.append("FB pin pulled too low. Indicates PWM controller shut off due to sensed primary over-voltage.")
            severity = "MAJOR"

        # Check Drain peak voltage spike (Snubber network evaluation)
        snubber_health = "HEALTHY"
        if drain_peak_voltage > 580.0:
            anomalies.append(f"Drain voltage spike ({drain_peak_voltage}V) approaching breakdown rating. Snubber diode or R-C circuit open.")
            snubber_health = "DEGRADED_EXCESSIVE_SPIKE"
            if severity != "CRITICAL":
                severity = "MAJOR"
        elif drain_peak_voltage < 300.0:
            anomalies.append("Abnormally low drain peak voltage. Possible transformer primary leakage or shorted turns.")

        # Check Optocoupler health
        opto_health = "NORMAL"
        if opto_emitter_voltage < 0.2:
            opto_health = "NO_CURRENT_TRANSFER_DEFECTIVE"
            anomalies.append("Optocoupler phototransistor output unresponsive. Current Transfer Ratio (CTR) collapsed.")
            severity = "CRITICAL"

        return {
            "status": severity,
            "vcc_rail_status": "NORMAL" if (9.0 <= vcc_rail_voltage <= 22.0) else "FAULT",
            "feedback_pin_status": "NORMAL" if (0.8 <= feedback_voltage_pin <= 4.5) else "FAULT",
            "snubber_circuit_health": snubber_health,
            "optocoupler_health": opto_health,
            "detected_anomalies": anomalies,
            "corrective_guidelines": [
                "Inspect RCD snubber diode (e.g. UF4007 or FR107) for reverse leakage",
                "Verify TL431 shunt regulator reference cathode voltage",
                "Replace secondary rail low-ESR electrolytic capacitors (1000uF 25V / 470uF 35V)",
                "Swap out 4-pin optocoupler (PC817/EL817)"
            ] if anomalies else ["All SMPS primary and secondary control loops within specification"]
        }

    def analyze_bldc_winding_symmetry(self, phase_u_resistance: float, phase_v_resistance: float,
                                      phase_w_resistance: float, phase_u_inductance_mh: float,
                                      phase_v_inductance_mh: float, phase_w_inductance_mh: float,
                                      megger_insulation_mohm: float) -> Dict[str, Any]:
        """
        Analyze stator winding symmetry and insulation resistance for BLDC / Inverter motors.
        Detects inter-turn short circuits, open windings, and dielectric breakdown to ground.
        """
        resistances = [phase_u_resistance, phase_v_resistance, phase_w_resistance]
        inductances = [phase_u_inductance_mh, phase_v_inductance_mh, phase_w_inductance_mh]

        avg_r = sum(resistances) / 3.0
        avg_l = sum(inductances) / 3.0

        if avg_r <= 0.0001:
            return {"error": "Phase resistances must be positive non-zero values"}

        # Calculate percentage deviations
        r_deviations = [abs(r - avg_r) / avg_r * 100.0 for r in resistances]
        l_deviations = [abs(l - avg_l) / avg_l * 100.0 for l in inductances]

        max_r_dev = max(r_deviations)
        max_l_dev = max(l_deviations)

        faults = []
        is_serviceable = True

        # Resistance tolerance: max 3% imbalance allowed in precision BLDC motors
        if max_r_dev > 5.0:
            faults.append(f"Excessive winding resistance imbalance ({round(max_r_dev, 2)}% > 5.0% limit). Potential partial short or corroded crimp.")
            is_serviceable = False
        elif max_r_dev > 2.5:
            faults.append(f"Borderline resistance imbalance ({round(max_r_dev, 2)}%). Monitor under thermal load.")

        # Inductance tolerance: max 7% imbalance allowed
        if max_l_dev > 8.0:
            faults.append(f"High inductance imbalance ({round(max_l_dev, 2)}%). Indicates inter-turn short circuit (turns ratio shift).")
            is_serviceable = False

        # Insulation resistance check (Megohmmeter at 500V DC)
        # IEC 60034 standard minimum: 1 MegaOhm + 1 MegaOhm per kV of rated voltage, typical target > 10 MegaOhms
        insulation_status = "HEALTHY"
        if megger_insulation_mohm < 2.0:
            faults.append(f"Critical insulation breakdown ({round(megger_insulation_mohm, 2)} M-Ohm < 2.0 M-Ohm minimum). Stator grounded.")
            insulation_status = "CRITICAL_GROUND_SHORT"
            is_serviceable = False
        elif megger_insulation_mohm < 10.0:
            faults.append(f"Moisture contamination or degraded insulation ({round(megger_insulation_mohm, 2)} M-Ohm). Bake-out or varnishing required.")
            insulation_status = "DEGRADED_MOISTURE"

        return {
            "average_resistance_ohms": round(avg_r, 4),
            "max_resistance_imbalance_percent": round(max_r_dev, 2),
            "average_inductance_mh": round(avg_l, 4),
            "max_inductance_imbalance_percent": round(max_l_dev, 2),
            "insulation_resistance_mohm": round(megger_insulation_mohm, 2),
            "insulation_status": insulation_status,
            "is_motor_serviceable": is_serviceable,
            "fault_diagnoses": faults if faults else ["All windings demonstrate balanced electromagnetic symmetry"],
            "recommended_technician_action": "Motor stator verified OK for IPM drive" if is_serviceable else "Replace stator assembly or rewind windings"
        }

    def calculate_total_harmonic_distortion(self, harmonic_amplitudes: List[float]) -> Dict[str, Any]:
        """
        Calculate Total Harmonic Distortion (THD) of inverter current waveform.
        harmonic_amplitudes[0] is Fundamental (H1, 50Hz/60Hz)
        harmonic_amplitudes[1..n] are H2, H3, H4, ...

        THD Formula:
        THD = sqrt(sum(H_n^2 for n=2..k)) / H_1 * 100%
        """
        if not harmonic_amplitudes or len(harmonic_amplitudes) < 2:
            return {"error": "Must provide at least fundamental and one higher harmonic"}

        h1 = harmonic_amplitudes[0]
        if h1 <= 0:
            return {"error": "Fundamental harmonic amplitude must be positive"}

        harmonics_sum_sq = sum(h ** 2 for h in harmonic_amplitudes[1:])
        thd_percent = (math.sqrt(harmonics_sum_sq) / h1) * 100.0

        compliance = "IEEE_519_COMPLIANT" if thd_percent <= 5.0 else "NON_COMPLIANT_EXCESSIVE_HARMONICS"

        return {
            "fundamental_amplitude": round(h1, 3),
            "higher_harmonics_count": len(harmonic_amplitudes) - 1,
            "thd_percentage": round(thd_percent, 2),
            "grid_compliance": compliance,
            "power_factor_displacement": round(1.0 / math.sqrt(1.0 + (thd_percent / 100.0) ** 2), 4),
            "filtering_recommendation": "LC or LCL low-pass passive harmonic filter required" if thd_percent > 8.0 else "Standard line choke sufficient"
        }

    def lookup_hardware_fault_code(self, fault_code: str) -> Dict[str, Any]:
        """Lookup standardized fault tree analysis for electronic error codes."""
        code_upper = fault_code.strip().upper()
        if code_upper in self.CIRCUIT_FAULT_MAPPINGS:
            entry = self.CIRCUIT_FAULT_MAPPINGS[code_upper]
            return {
                "fault_code": code_upper,
                "recognized": True,
                "circuit_block": entry['circuit_block'],
                "probable_causes": entry['probable_causes'],
                "actionable_test_steps": entry['actionable_test_steps']
            }

        # Fuzzy match
        for key, entry in self.CIRCUIT_FAULT_MAPPINGS.items():
            if code_upper in key or key.startswith(code_upper):
                return {
                    "fault_code": key,
                    "recognized": True,
                    "circuit_block": entry['circuit_block'],
                    "probable_causes": entry['probable_causes'],
                    "actionable_test_steps": entry['actionable_test_steps']
                }

        return {
            "fault_code": fault_code,
            "recognized": False,
            "message": f"Fault code {fault_code} not found in power electronics fault tree.",
            "available_codes": list(self.CIRCUIT_FAULT_MAPPINGS.keys())
        }


# Global singleton instance for high-throughput invocation
power_electronics_service = PowerElectronicsEngine()

# Validated IEEE 519 harmonic standards compliance
