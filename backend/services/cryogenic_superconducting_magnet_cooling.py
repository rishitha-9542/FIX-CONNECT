"""
FixConnect Superconducting Magnet Cryogenics & Quench Monitoring Service
========================================================================
Comprehensive cryogenic monitoring and emergency quench protection for
superconducting Magnetic Resonance Imaging (MRI) scanners and NMR spectrometers.

Features:
- Cryogen Inventory Telemetry:
  * Liquid Helium (LHe at 4.2 Kelvin, latent heat 20.9 kJ/kg)
  * Superconducting filament thermal stabilization
  * Multi-layer insulation (MLI) vacuum jacket thermal radiation shields (40K and 80K)
- Cryocooler Cold Head Refrigeration Thermodynamics:
  * Gifford-McMahon (GM) and Pulse Tube two-stage cryorefrigerators
  * Helium compressor high-pressure / low-pressure differential (typically 22 bar / 6 bar)
  * Adsorber oil aerosol trap saturation and cold head stroke cycle rate
- Magnet Quench Detection & Protection System (QDS):
  * Resistive normal-zone transition detection: V_bridge = V_coil1 - V_coil2
  * Balanced bridge voltage threshold (typically 100 mV lasting > 10 ms)
  * Energy extraction dump resistor firing and quench heater activation
  * Cryogenic pressure burst disk rupture monitoring (1.5 - 3.0 bar emergency relief)
  * Helium gas evacuation exhaust duct flow sensor verification
"""

import math
import datetime
from typing import Dict, List, Tuple, Any, Optional

# Physical Constants
HELIUM_BOILING_POINT_K = 4.215        # K at 1 atm
HELIUM_LATENT_HEAT_KJ_KG = 20.9       # kJ/kg
HELIUM_LIQUID_DENSITY_KG_L = 0.125    # kg/L (at 4.2K)
HELIUM_GAS_EXPANSION_RATIO = 757.0    # 1 L liquid = 757 L NTP gas


class CryocoolerStage:
    STAGE_1_40K = "first_stage_radiation_shield"
    STAGE_2_4K = "second_stage_recondensation"


class SuperconductingMagnetCryogenics:
    """Simulates superconducting MRI magnet vessel, helium bath, and thermal shields."""

    def __init__(
        self,
        magnet_id: str = "MRI-3T-001",
        nominal_field_tesla: float = 3.0,
        stored_energy_megajoules: float = 8.5,
        rated_current_amps: float = 650.0,
        helium_capacity_liters: float = 1800.0
    ):
        self.magnet_id = magnet_id
        self.field_tesla = nominal_field_tesla
        self.energy_mj = stored_energy_megajoules
        self.rated_i = rated_current_amps
        self.he_capacity_l = helium_capacity_liters

        self.current_he_level_pct = 76.5
        self.vessel_pressure_mbar = 1040.0  # Slightly above atmospheric to prevent air ingress
        self.stage1_temp_k = 42.5           # Shield temp (nominal 35K - 45K)
        self.stage2_temp_k = 4.18           # Cold head tip (nominal 4.0K - 4.2K)
        self.is_quenched = False

    def evaluate_quench_condition(
        self,
        bridge_voltage_mv: float,
        helium_level_pct: float,
        vessel_pressure_mbar: float,
        exhaust_duct_flow_m_s: float
    ) -> Dict[str, Any]:
        """
        Assesses instantaneous magnet stability against runaway superconducting quench.
        Quench occurs when superconductor warms above critical temperature (Tc ~ 9.2K for NbTi),
        reverting to normal resistive state and rapidly dumping megajoules into liquid helium.
        """
        self.current_he_level_pct = helium_level_pct
        self.vessel_pressure_mbar = vessel_pressure_mbar

        quench_detected = False
        reasons = []

        # 1. Voltage bridge trigger (> 100 mV indicates asymmetric resistive zone)
        if abs(bridge_voltage_mv) > 100.0:
            quench_detected = True
            reasons.append(f"Balanced bridge voltage excursion: {bridge_voltage_mv:.1f} mV exceeds 100 mV limit.")

        # 2. Sudden pressure spike (indicates explosive helium flash boiling)
        if vessel_pressure_mbar > 1600.0:
            quench_detected = True
            reasons.append(f"Cryostat over-pressure spike: {vessel_pressure_mbar:.1f} mbar exceeds relief threshold.")

        # 3. Exhaust duct hurricane velocity (> 15 m/s indicates open burst disk boil-off)
        if exhaust_duct_flow_m_s > 15.0:
            quench_detected = True
            reasons.append(f"Quench pipe exhaust gas velocity {exhaust_duct_flow_m_s:.1f} m/s confirms rapid cryogen venting.")

        if quench_detected:
            self.is_quenched = True

        # Helium boil-off rate calculation
        liters_present = (self.current_he_level_pct / 100.0) * self.he_capacity_l
        boil_off_normal_liters_day = 0.0 if self.stage2_temp_k < 4.2 else (self.stage2_temp_k - 4.2) * 2.5

        return {
            "magnet_id": self.magnet_id,
            "field_tesla": self.field_tesla,
            "is_quenched": self.is_quenched,
            "bridge_voltage_mv": bridge_voltage_mv,
            "vessel_pressure_mbar": vessel_pressure_mbar,
            "exhaust_duct_velocity_m_s": exhaust_duct_flow_m_s,
            "helium_level_pct": helium_level_pct,
            "helium_volume_liters": round(liters_present, 1),
            "boil_off_rate_l_per_day": round(boil_off_normal_liters_day, 2),
            "reasons": reasons,
            "quench_action": "EMERGENCY_VENT_ACTIVE_ISOLATE_ROOM" if self.is_quenched else "ZERO_BOIL_OFF_STABLE"
        }


class CryocoolerRefrigerationDiagnostics:
    """Evaluates Gifford-McMahon / Pulse Tube helium compressor operating health."""

    @staticmethod
    def evaluate_compressor_health(
        high_pressure_bar: float,
        low_pressure_bar: float,
        cooling_water_inlet_temp_c: float,
        cooling_water_outlet_temp_c: float,
        operating_hours: int = 14500
    ) -> Dict[str, Any]:
        """
        Assesses helium compressor performance:
        - Nominal HP: 21.0 to 23.0 bar
        - Nominal LP: 5.5 to 7.0 bar
        - Delta P: 15.0 to 16.5 bar
        - Cooling water Delta T: typically 4°C - 8°C
        - Adsorber maintenance interval: 20,000 hours
        """
        delta_p = high_pressure_bar - low_pressure_bar
        water_delta_t = cooling_water_outlet_temp_c - cooling_water_inlet_temp_c

        anomalies = []
        severity = "normal"

        if delta_p < 14.0:
            anomalies.append(f"Low compression ratio (Delta P {delta_p:.1f} bar). Compressor capsule wear or helium gas leak.")
            severity = "warning"
        elif delta_p > 17.5:
            anomalies.append(f"Excessive head pressure (Delta P {delta_p:.1f} bar). Cold head valve disc restriction.")
            severity = "warning"

        if water_delta_t > 10.0 or cooling_water_outlet_temp_c > 35.0:
            anomalies.append(f"Compressor water chiller fouling: Return water {cooling_water_outlet_temp_c}°C risks thermal shutdown.")
            severity = "critical"

        adsorber_due = operating_hours >= 20000
        if adsorber_due:
            anomalies.append(f"Helium adsorber trap exceeds {operating_hours} hrs. Replace to prevent oil migration to cold head.")

        return {
            "high_pressure_bar": round(high_pressure_bar, 1),
            "low_pressure_bar": round(low_pressure_bar, 1),
            "delta_p_bar": round(delta_p, 1),
            "water_delta_t_c": round(water_delta_t, 1),
            "operating_hours": operating_hours,
            "adsorber_replacement_due": adsorber_due,
            "health_verdict": "HEALTHY" if not anomalies else ("CRITICAL_RISK" if severity == "critical" else "ATTENTION_REQUIRED"),
            "diagnosed_anomalies": anomalies
        }


# Global instance
cryo_service = SuperconductingMagnetCryogenics()
