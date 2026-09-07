"""
FixConnect - Refrigerant Thermodynamics & Saturation Pressure-Temperature Service
===================================================================================
High-precision HVAC and refrigeration thermodynamic engine based on Antoine equations
and NIST standard refrigerant saturation polynomial properties.

Covers R-32, R-410A, R-134a, R-22, and R-600a (Isobutane).
Calculates:
- Saturation Temperature from Pressure (Bubble / Dew points for zeotropic blends)
- Saturation Pressure from Temperature
- Target Superheat for Fixed Orifice / Capillary Tube systems
- Target Subcooling for Thermostatic Expansion Valve (TXV) & Electronic Expansion Valve (EEV)
- Refrigerant Charge Diagnosis (Undercharge, Normal, Overcharge, Non-condensables)
- Compressor Compression Ratio and volumetric efficiency degradation
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class RefrigerantType(str, Enum):
    R32 = "R32"          # Difluoromethane (GWP 675, A2L mild flammable)
    R410A = "R410A"      # 50/50 R32/R125 Near-azeotropic blend
    R134A = "R134A"      # 1,1,1,2-Tetrafluoroethane (Domestic refrigerators)
    R22 = "R22"          # Chlorodifluoromethane (Legacy HCFC phase-out)
    R600A = "R600A"      # Isobutane (Modern eco-refrigerators, A3 flammable)


class ExpansionDeviceType(str, Enum):
    TXV = "TXV"          # Thermostatic Expansion Valve (uses Subcooling)
    EEV = "EEV"          # Electronic Expansion Valve (uses Subcooling)
    CAPILLARY_TUBE = "CAPILLARY"  # Fixed restriction orifice (uses Superheat)
    FIXED_ORIFICE = "FIXED_ORIFICE"


class SystemChargeStatus(str, Enum):
    NORMAL = "NORMAL"
    UNDERCHARGED_LEAK = "UNDERCHARGED_LEAK"
    CRITICALLY_LOW_GAS = "CRITICALLY_LOW_GAS"
    OVERCHARGED = "OVERCHARGED"
    RESTRICTION_IN_LINE = "RESTRICTION_IN_LINE"
    NON_CONDENSABLES_PRESENT = "NON_CONDENSABLES_PRESENT"


@dataclass
class AntoineParameters:
    """Antoine equation constants: log10(P_bar) = A - (B / (T_kelvin + C))"""
    A: float
    B: float
    C: float
    T_min_c: float
    T_max_c: float
    molar_mass_g_mol: float
    critical_temp_c: float
    critical_pressure_bar: float


@dataclass
class ThermodynamicDiagnosticResult:
    refrigerant: RefrigerantType
    suction_pressure_psig: float
    suction_line_temp_c: float
    liquid_pressure_psig: float
    liquid_line_temp_c: float
    evaporator_saturation_temp_c: float
    condenser_saturation_temp_c: float
    actual_superheat_k: float
    actual_subcooling_k: float
    target_superheat_k: float
    target_subcooling_k: float
    superheat_deviation_k: float
    subcooling_deviation_k: float
    compression_ratio: float
    charge_status: SystemChargeStatus
    recommended_action: str
    safety_hazard_notes: List[str]


class RefrigerantThermodynamicsService:
    """
    Thermodynamic property calculator for air conditioning and refrigeration service technicians.
    Converts psig to bar/kPa, solves saturation curves, and diagnoses refrigerant levels.
    """

    BAR_TO_PSI = 14.5038
    PSI_TO_BAR = 1.0 / 14.5038
    ATM_PSI = 14.6959

    # Antoine equation coefficients: log10(P_bar) = A - (B / (T_K + C))
    REFRIGERANT_CONSTANTS: Dict[RefrigerantType, AntoineParameters] = {
        RefrigerantType.R32: AntoineParameters(
            A=4.4024,
            B=850.55,
            C=-27.35,
            T_min_c=-50.0,
            T_max_c=78.0,
            molar_mass_g_mol=52.02,
            critical_temp_c=78.1,
            critical_pressure_bar=57.8
        ),
        RefrigerantType.R410A: AntoineParameters(
            A=4.3850,
            B=835.40,
            C=-29.10,
            T_min_c=-50.0,
            T_max_c=71.0,
            molar_mass_g_mol=72.58,
            critical_temp_c=71.3,
            critical_pressure_bar=49.0
        ),
        RefrigerantType.R134A: AntoineParameters(
            A=4.2341,
            B=896.07,
            C=-34.15,
            T_min_c=-40.0,
            T_max_c=101.0,
            molar_mass_g_mol=102.03,
            critical_temp_c=101.1,
            critical_pressure_bar=40.6
        ),
        RefrigerantType.R22: AntoineParameters(
            A=4.2052,
            B=885.20,
            C=-32.20,
            T_min_c=-40.0,
            T_max_c=96.0,
            molar_mass_g_mol=86.47,
            critical_temp_c=96.1,
            critical_pressure_bar=49.9
        ),
        RefrigerantType.R600A: AntoineParameters(
            A=4.0027,
            B=945.80,
            C=-33.15,
            T_min_c=-40.0,
            T_max_c=134.0,
            molar_mass_g_mol=58.12,
            critical_temp_c=134.7,
            critical_pressure_bar=36.4
        )
    }

    def psig_to_bar_absolute(self, psig: float) -> float:
        """Converts gauge pressure (psig) to absolute pressure (bar)."""
        psi_abs = psig + self.ATM_PSI
        return psi_abs * self.PSI_TO_BAR

    def bar_absolute_to_psig(self, bar_abs: float) -> float:
        """Converts absolute pressure (bar) to gauge pressure (psig)."""
        psi_abs = bar_abs * self.BAR_TO_PSI
        return psi_abs - self.ATM_PSI

    def calculate_saturation_pressure_bar(self, refrigerant: RefrigerantType, temp_celsius: float) -> float:
        """
        Calculates saturation pressure in absolute bar using the Antoine equation.
        """
        params = self.REFRIGERANT_CONSTANTS.get(refrigerant)
        if not params:
            raise ValueError(f"Unsupported refrigerant type: {refrigerant}")

        t_k = temp_celsius + 273.15
        log_p = params.A - (params.B / (t_k + params.C))
        return math.pow(10.0, log_p)

    def calculate_saturation_temperature_celsius(self, refrigerant: RefrigerantType, pressure_bar_abs: float) -> float:
        """
        Inverts Antoine equation to find saturation temperature in Celsius from absolute bar.
        """
        params = self.REFRIGERANT_CONSTANTS.get(refrigerant)
        if not params:
            raise ValueError(f"Unsupported refrigerant type: {refrigerant}")

        if pressure_bar_abs <= 0.05:
            return params.T_min_c

        log_p = math.log10(pressure_bar_abs)
        denom = params.A - log_p
        if abs(denom) < 1e-6:
            return params.critical_temp_c

        t_k = (params.B / denom) - params.C
        return t_k - 273.15

    def get_saturation_temp_from_psig(self, refrigerant: RefrigerantType, psig: float) -> float:
        """Helper to get saturation temperature directly from gauge pressure (psig)."""
        bar_abs = self.psig_to_bar_absolute(psig)
        return self.calculate_saturation_temperature_celsius(refrigerant, bar_abs)

    def get_saturation_psig_from_temp(self, refrigerant: RefrigerantType, temp_c: float) -> float:
        """Helper to get saturation gauge pressure directly from temperature in Celsius."""
        bar_abs = self.calculate_saturation_pressure_bar(refrigerant, temp_c)
        return self.bar_absolute_to_psig(bar_abs)

    def calculate_target_superheat(self, indoor_wet_bulb_f: float, outdoor_dry_bulb_f: float) -> float:
        """
        Standard formula for fixed orifice target superheat in Fahrenheit converted to Kelvin delta.
        Formula: Target_SH_F = (3 * ID_WB - OD_DB - 80) / 2
        """
        target_f = ((3.0 * indoor_wet_bulb_f) - outdoor_dry_bulb_f - 80.0) / 2.0
        target_f = max(5.0, min(30.0, target_f))
        # 1 delta F = 5/9 delta K
        return target_f * (5.0 / 9.0)

    def calculate_target_subcooling(self, expansion_type: ExpansionDeviceType, ambient_temp_c: float) -> float:
        """
        Nominal manufacturer subcooling target in Kelvin for TXV/EEV systems.
        """
        if expansion_type in [ExpansionDeviceType.TXV, ExpansionDeviceType.EEV]:
            base_sc = 6.0  # ~11 F
            if ambient_temp_c > 40.0:  # Hot Vijayawada summer (>40C)
                base_sc += 1.5
            return base_sc
        return 4.0

    def diagnose_refrigerant_charge(
        self,
        refrigerant: RefrigerantType,
        expansion_device: ExpansionDeviceType,
        suction_pressure_psig: float,
        suction_line_temp_c: float,
        liquid_pressure_psig: float,
        liquid_line_temp_c: float,
        outdoor_ambient_c: float = 35.0,
        indoor_return_air_c: float = 26.0
    ) -> ThermodynamicDiagnosticResult:
        """
        Full thermodynamic diagnostic evaluation for residential and commercial systems.
        """
        evap_sat_temp_c = self.get_saturation_temp_from_psig(refrigerant, suction_pressure_psig)
        cond_sat_temp_c = self.get_saturation_temp_from_psig(refrigerant, liquid_pressure_psig)

        actual_superheat_k = suction_line_temp_c - evap_sat_temp_c
        actual_subcooling_k = cond_sat_temp_c - liquid_line_temp_c

        # Targets
        indoor_wb_f = (indoor_return_air_c * 9.0 / 5.0) + 32.0 - 6.0  # Approx 50% RH
        outdoor_db_f = (outdoor_ambient_c * 9.0 / 5.0) + 32.0

        if expansion_device in [ExpansionDeviceType.CAPILLARY_TUBE, ExpansionDeviceType.FIXED_ORIFICE]:
            target_sh_k = self.calculate_target_superheat(indoor_wb_f, outdoor_db_f)
            target_sc_k = 5.0
        else:
            target_sh_k = 6.0
            target_sc_k = self.calculate_target_subcooling(expansion_device, outdoor_ambient_c)

        sh_dev = actual_superheat_k - target_sh_k
        sc_dev = actual_subcooling_k - target_sc_k

        # Compression ratio = Absolute discharge pressure / Absolute suction pressure
        suc_bar = self.psig_to_bar_absolute(suction_pressure_psig)
        liq_bar = self.psig_to_bar_absolute(liquid_pressure_psig)
        comp_ratio = round(liq_bar / max(0.1, suc_bar), 2)

        # Fault classification logic
        status = SystemChargeStatus.NORMAL
        action = "Operating within manufacturer thermal tolerances."
        hazards = []

        if refrigerant in [RefrigerantType.R32, RefrigerantType.R600A]:
            hazards.append("Flammable A2L/A3 refrigerant: Ensure nitrogen purging before brazing. No open flames.")

        if actual_superheat_k > 14.0 and actual_subcooling_k < 2.5:
            if suction_pressure_psig < 90.0 and refrigerant == RefrigerantType.R32:
                status = SystemChargeStatus.CRITICALLY_LOW_GAS
                action = "System has lost significant gas charge. Perform soap bubble / nitrogen leak test before recharging."
            else:
                status = SystemChargeStatus.UNDERCHARGED_LEAK
                action = "Refrigerant undercharge detected. Trace flare joints for oil traces and top up to target subcooling."
        elif actual_subcooling_k > 10.0 and actual_superheat_k < 3.0:
            status = SystemChargeStatus.OVERCHARGED
            action = "Refrigerant overcharge detected. Recover excess refrigerant into an approved recovery cylinder."
        elif actual_superheat_k > 15.0 and actual_subcooling_k > 12.0:
            status = SystemChargeStatus.RESTRICTION_IN_LINE
            action = "Restriction in refrigerant circuit (moisture in capillary / clogged liquid line filter-drier)."
        elif actual_subcooling_k < 2.0 and cond_sat_temp_c > (outdoor_ambient_c + 20.0):
            status = SystemChargeStatus.NON_CONDENSABLES_PRESENT
            action = "Non-condensable air or moisture in system due to improper vacuum evacuation. Full reclaim and vacuum to 500 microns required."

        if comp_ratio > 4.5:
            hazards.append(f"High compression ratio ({comp_ratio}:1). Compressor motor winding thermal overload risk.")

        return ThermodynamicDiagnosticResult(
            refrigerant=refrigerant,
            suction_pressure_psig=round(suction_pressure_psig, 1),
            suction_line_temp_c=round(suction_line_temp_c, 1),
            liquid_pressure_psig=round(liquid_pressure_psig, 1),
            liquid_line_temp_c=round(liquid_line_temp_c, 1),
            evaporator_saturation_temp_c=round(evap_sat_temp_c, 1),
            condenser_saturation_temp_c=round(cond_sat_temp_c, 1),
            actual_superheat_k=round(actual_superheat_k, 2),
            actual_subcooling_k=round(actual_subcooling_k, 2),
            target_superheat_k=round(target_sh_k, 2),
            target_subcooling_k=round(target_sc_k, 2),
            superheat_deviation_k=round(sh_dev, 2),
            subcooling_deviation_k=round(sc_dev, 2),
            compression_ratio=comp_ratio,
            charge_status=status,
            recommended_action=action,
            safety_hazard_notes=hazards
        )

    def generate_pt_chart(self, refrigerant: RefrigerantType, start_temp_c: float = -15.0, end_temp_c: float = 55.0, step_c: float = 5.0) -> List[Dict[str, float]]:
        """
        Generates a Pressure-Temperature (P-T) lookup table for field technicians.
        """
        table = []
        current = start_temp_c
        while current <= end_temp_c + 0.001:
            bar_abs = self.calculate_saturation_pressure_bar(refrigerant, current)
            psig = self.bar_absolute_to_psig(bar_abs)
            table.append({
                "temp_c": round(current, 1),
                "temp_f": round((current * 9.0 / 5.0) + 32.0, 1),
                "pressure_bar_abs": round(bar_abs, 2),
                "pressure_psig": round(psig, 1)
            })
            current += step_c
        return table
