"""
FixConnect - Smart Energy Meter & Power Quality Engineering Engine
===================================================================
High-precision electrical power quality calculations per IEEE 1159 and IEC 61000-4-30:
- Active (kW), Reactive (kVAR), and Apparent (kVA) Power Triangle
- Total Power Factor (TPF) vs Displacement Power Factor (DPF) under harmonic distortion
- Fortescue Symmetrical Components: Positive (V1), Negative (V2), and Zero (V0) sequence
- Voltage Unbalance Factor (VUF) and Current Unbalance Factor (IUF)
- Triplen 3rd harmonic neutral conductor thermal overload modeling
- Shunt capacitor bank kVAR sizing for power factor correction (PFC)

Zero external dependencies - 100% pure Python computational electrical engineering.
"""

import math
from typing import Dict, List, Tuple, Optional, Any


class SmartMeterPowerQualityEngine:
    """
    3-phase electrical power quality and energy meter analytics engine.
    """

    TWO_PI = 2.0 * math.pi
    SQRT_3 = math.sqrt(3.0)

    # Fortescue Transformation Operator a = exp(j * 120 deg) = -0.5 + j * (sqrt(3)/2)
    A_OPERATOR = complex(-0.5, math.sqrt(3.0) / 2.0)
    A_SQUARED = complex(-0.5, -math.sqrt(3.0) / 2.0)

    def __init__(self):
        self._analysis_log = []

    def compute_power_triangle_and_power_factor(self, v_rms: float, i_rms: float,
                                                phase_angle_deg: float,
                                                thd_i_percent: float = 0.0) -> Dict[str, Any]:
        """
        Compute active, reactive, apparent, and distortion power:
        S = V_rms * I_rms (Apparent Power, VA)
        DPF = cos(phi) (Displacement Power Factor)
        P = V_rms * I_1_rms * cos(phi) (Active Power, Watts)
        Q = V_rms * I_1_rms * sin(phi) (Reactive Power, VAR)
        TPF = DPF / sqrt(1 + (THD_I / 100)^2) (Total Power Factor)
        D = sqrt(S^2 - P^2 - Q^2) (Distortion Power, VARd)
        """
        s_apparent_va = v_rms * i_rms

        phi_rad = math.radians(phase_angle_deg)
        dpf = math.cos(phi_rad)

        # Fundamental current component: I_1 = I_rms / sqrt(1 + (THD_I/100)^2)
        thd_ratio = thd_i_percent / 100.0
        i_fundamental = i_rms / math.sqrt(1.0 + (thd_ratio ** 2))

        p_active_watts = v_rms * i_fundamental * math.cos(phi_rad)
        q_reactive_var = v_rms * i_fundamental * math.sin(phi_rad)

        tpf = dpf / math.sqrt(1.0 + (thd_ratio ** 2))

        # Distortion power
        sq_diff = max(0.0, (s_apparent_va ** 2) - (p_active_watts ** 2) - (q_reactive_var ** 2))
        d_distortion_var = math.sqrt(sq_diff)

        compliance = "BEE_COMPLIANT_HIGH_PF" if tpf >= 0.95 else "POOR_POWER_FACTOR_SURCHARGE_RISK"

        return {
            "v_rms_volts": round(v_rms, 2),
            "i_rms_amps": round(i_rms, 2),
            "i_fundamental_amps": round(i_fundamental, 2),
            "phase_angle_deg": round(phase_angle_deg, 1),
            "thd_i_percent": round(thd_i_percent, 1),
            "active_power_kw": round(p_active_watts / 1000.0, 3),
            "reactive_power_kvar": round(q_reactive_var / 1000.0, 3),
            "apparent_power_kva": round(s_apparent_va / 1000.0, 3),
            "distortion_power_kvard": round(d_distortion_var / 1000.0, 3),
            "displacement_power_factor": round(dpf, 3),
            "total_power_factor": round(tpf, 3),
            "compliance_grade": compliance
        }

    def compute_symmetrical_components(self, v_a: complex, v_b: complex, v_c: complex) -> Dict[str, Any]:
        """
        Fortescue Symmetrical Components for unbalanced 3-phase systems:
        [V_0] = (1/3) * (V_a + V_b + V_c)             (Zero Sequence)
        [V_1] = (1/3) * (V_a + a * V_b + a^2 * V_c)   (Positive Sequence)
        [V_2] = (1/3) * (V_a + a^2 * V_b + a * V_c)   (Negative Sequence)
        Voltage Unbalance Factor VUF = |V_2| / |V_1| * 100%
        """
        v_0 = (v_a + v_b + v_c) / 3.0
        v_1 = (v_a + (self.A_OPERATOR * v_b) + (self.A_SQUARED * v_c)) / 3.0
        v_2 = (v_a + (self.A_SQUARED * v_b) + (self.A_OPERATOR * v_c)) / 3.0

        mag_0 = abs(v_0)
        mag_1 = abs(v_1)
        mag_2 = abs(v_2)

        vuf_percent = (mag_2 / max(0.001, mag_1)) * 100.0

        # IEC 61000-2-2 / IEEE standard maximum permissible VUF is 2.0%
        # Beyond 2% unbalance, 3-phase motor insulation overheats exponentially
        is_unbalance_acceptable = vuf_percent <= 2.0

        # NEMA MG-1 motor derating factor for unbalance
        derating_factor = 1.0 - (2.0 * ((vuf_percent / 100.0) ** 2)) if vuf_percent <= 5.0 else 0.75

        return {
            "positive_sequence_v1_volts": round(mag_1, 2),
            "negative_sequence_v2_volts": round(mag_2, 2),
            "zero_sequence_v0_volts": round(mag_0, 2),
            "voltage_unbalance_factor_percent": round(vuf_percent, 2),
            "is_within_iec_limit": is_unbalance_acceptable,
            "nema_motor_derating_factor": round(max(0.5, derating_factor), 3),
            "diagnosis": (
                "Unbalance exceeds 2.0% limit. Risk of motor stator thermal destruction."
                if not is_unbalance_acceptable else "3-phase voltage symmetry within standard utility tolerance"
            )
        }

    def calculate_neutral_current_with_triplen_harmonics(self, i_a: float, i_b: float, i_c: float,
                                                         third_harmonic_percent: float = 30.0) -> Dict[str, Any]:
        """
        Calculate neutral conductor current in 3-phase 4-wire systems under non-linear loads.
        Triplen harmonics (3rd, 9th, 15th...) are zero-sequence and add arithmetically in neutral:
        I_neutral_fund = sqrt(I_a^2 + I_b^2 + I_c^2 - I_a*I_b - I_b*I_c - I_c*I_a)
        I_triplen = 3 * I_phase_avg * (THD_3 / 100)
        I_neutral_total = sqrt(I_neutral_fund^2 + I_triplen^2)
        """
        # Fundamental unbalance neutral current
        fund_unbalance_sq = (i_a**2 + i_b**2 + i_c**2) - (i_a*i_b + i_b*i_c + i_c*i_a)
        i_neutral_fund = math.sqrt(max(0.0, fund_unbalance_sq))

        # Triplen 3rd harmonic additive component
        avg_phase_current = (i_a + i_b + i_c) / 3.0
        i_triplen_single_phase = avg_phase_current * (third_harmonic_percent / 100.0)
        i_triplen_neutral = 3.0 * i_triplen_single_phase  # Adds in phase!

        i_neutral_total = math.sqrt((i_neutral_fund ** 2) + (i_triplen_neutral ** 2))

        # Neutral sizing check (per NEC / IEC: if I_neutral > 100% of phase current, neutral wire must be 200% sized)
        max_phase = max(i_a, i_b, i_c)
        neutral_ratio = i_neutral_total / max(1.0, max_phase)
        is_neutral_overloaded = neutral_ratio > 1.0

        return {
            "phase_currents_amps": [round(i_a, 1), round(i_b, 1), round(i_c, 1)],
            "fundamental_unbalance_neutral_amps": round(i_neutral_fund, 2),
            "third_harmonic_neutral_amps": round(i_triplen_neutral, 2),
            "total_neutral_current_amps": round(i_neutral_total, 2),
            "neutral_to_phase_ratio": round(neutral_ratio, 2),
            "is_neutral_overloaded": is_neutral_overloaded,
            "recommended_action": (
                "Install active harmonic filter or double-sized neutral conductor to prevent neutral burnout"
                if is_neutral_overloaded else "Neutral current within rated phase conductor ampacity"
            )
        }

    def size_pfc_capacitor_bank(self, active_power_kw: float, current_power_factor: float,
                                target_power_factor: float = 0.98) -> Dict[str, Any]:
        """
        Calculate required shunt capacitor bank rating (kVAR) to improve power factor:
        Q_c = P * (tan(phi_1) - tan(phi_2))
        """
        if current_power_factor >= target_power_factor:
            return {
                "active_power_kw": active_power_kw,
                "current_pf": current_power_factor,
                "target_pf": target_power_factor,
                "required_kvar": 0.0,
                "message": "Current power factor already satisfies or exceeds target"
            }

        phi_1 = math.acos(max(0.1, min(0.99, current_power_factor)))
        phi_2 = math.acos(max(0.1, min(0.999, target_power_factor)))

        tan_phi_1 = math.tan(phi_1)
        tan_phi_2 = math.tan(phi_2)

        required_kvar = active_power_kw * (tan_phi_1 - tan_phi_2)

        return {
            "active_power_kw": active_power_kw,
            "current_power_factor": round(current_power_factor, 3),
            "target_power_factor": round(target_power_factor, 3),
            "tan_phi_initial": round(tan_phi_1, 3),
            "tan_phi_target": round(tan_phi_2, 3),
            "required_capacitor_bank_kvar": math.ceil(required_kvar),
            "reduction_in_apparent_kva": round((active_power_kw / current_power_factor) - (active_power_kw / target_power_factor), 2)
        }


# Global singleton instance
smart_meter_power_quality_engine = SmartMeterPowerQualityEngine()
