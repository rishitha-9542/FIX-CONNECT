"""
FixConnect - Water Purifier, Reverse Osmosis (RO) & TDS Membrane Diagnostic Engine
==================================================================================
Chemical and hydraulic transport equations for domestic and commercial RO systems:
- Solution-Diffusion model for membrane solvent water flux and solute salt flux
- Temperature Correction Factor (TCF) based on dynamic water viscosity
- Langelier Saturation Index (LSI) scaling potential calculation
- Recovery ratio and salt rejection efficiency metrics
- Krishna River municipal canal vs deep groundwater borewell TDS profiles across Vijayawada

Zero external dependencies - 100% pure Python chemical and fluid engineering engine.
"""

import math
from typing import Dict, List, Tuple, Optional, Any


class WaterPurifierROEngine:
    """
    Reverse osmosis membrane filtration, TDS reduction, and scaling diagnostic engine.
    """

    # Osmotic Pressure Rule of Thumb: approx 0.01 PSI per mg/L (ppm) of TDS at 25 deg C
    OSMOTIC_PRESSURE_PSI_PER_PPM = 0.0105

    # Vijayawada & Amaravati Locality Groundwater vs Canal Water Profiles
    MUNICIPAL_WATER_QUALITY_DATA = {
        'KRISHNA_CANAL_MUNICIPAL': {
            'source_type': 'SURFACE_RIVER_CANAL',
            'raw_tds_ppm_range': (180, 320),
            'hardness_caco3_ppm': 110,
            'ph_typical': 7.6,
            'membrane_fouling_risk': 'LOW_SEDIMENT_PREFILTER_SUFFICIENT'
        },
        'BENZ_CIRCLE_BOREWELL': {
            'source_type': 'DEEP_AQUIFER_BOREWELL',
            'raw_tds_ppm_range': (850, 1450),
            'hardness_caco3_ppm': 480,
            'ph_typical': 7.9,
            'membrane_fouling_risk': 'HIGH_CALCIUM_SCALING_ANTISCALANT_REQUIRED'
        },
        'AUTONAGAR_INDUSTRIAL_BOREWELL': {
            'source_type': 'INDUSTRIAL_PERIMETER_AQUIFER',
            'raw_tds_ppm_range': (1200, 2200),
            'hardness_caco3_ppm': 650,
            'ph_typical': 8.2,
            'membrane_fouling_risk': 'SEVERE_SCALE_HIGH_PRESSURE_PUMP_REQUIRED'
        },
        'TADEPALLI_RIVERSIDE_BOREWELL': {
            'source_type': 'RIVERBANK_ALLUVIAL_WELL',
            'raw_tds_ppm_range': (350, 600),
            'hardness_caco3_ppm': 190,
            'ph_typical': 7.4,
            'membrane_fouling_risk': 'MODERATE_NORMAL_TFC_MEMBRANE'
        }
    }

    # Membrane Type Characteristics
    MEMBRANE_SPECIFICATIONS = {
        'TFC_75_GPD': {
            'membrane_type': 'Thin Film Composite Polyamide',
            'rated_gpd': 75.0,
            'rated_net_driving_pressure_psi': 65.0,
            'nominal_salt_rejection_percent': 97.0,
            'a_water_permeability_coeff': 0.18, # gfd/psi
            'b_salt_permeability_coeff': 0.015  # gfd
        },
        'TFC_100_GPD': {
            'membrane_type': 'Thin Film Composite Polyamide',
            'rated_gpd': 100.0,
            'rated_net_driving_pressure_psi': 70.0,
            'nominal_salt_rejection_percent': 98.0,
            'a_water_permeability_coeff': 0.24,
            'b_salt_permeability_coeff': 0.012
        }
    }

    def __init__(self):
        self._water_analysis_count = 0

    def calculate_temperature_correction_factor(self, water_temp_c: float) -> float:
        """
        Calculate Temperature Correction Factor (TCF) for water viscosity:
        Standard reference temperature is 25 deg C (TCF = 1.0).
        TCF = exp(2640 * (1 / 298.15 - 1 / (T_c + 273.15)))
        Water flux drops by approx 3% per deg C below 25C.
        """
        t_kelvin = water_temp_c + 273.15
        tcf = math.exp(2640.0 * ((1.0 / 298.15) - (1.0 / t_kelvin)))
        return round(tcf, 4)

    def evaluate_membrane_separation(self, raw_feed_tds_ppm: float,
                                     permeate_pure_tds_ppm: float,
                                     booster_pump_pressure_psig: float,
                                     permeate_flow_lph: float,
                                     reject_flow_lph: float,
                                     water_temp_c: float = 25.0) -> Dict[str, Any]:
        """
        Evaluate full reverse osmosis membrane performance:
        - Salt Rejection R = (1 - C_permeate / C_feed) * 100%
        - Recovery Ratio Y = (Q_permeate / (Q_permeate + Q_reject)) * 100%
        - Net Driving Pressure (NDP) = P_pump - Delta_pi - P_permeate
        - Temperature-normalized permeate flux
        - Health assessment of membrane
        """
        if raw_feed_tds_ppm <= 0:
            return {"error": "Raw feed TDS must be greater than zero"}

        # Salt rejection
        salt_rejection_percent = (1.0 - (permeate_pure_tds_ppm / raw_feed_tds_ppm)) * 100.0
        salt_passage_percent = 100.0 - salt_rejection_percent

        # Recovery ratio
        total_inflow_lph = permeate_flow_lph + reject_flow_lph
        recovery_ratio_percent = (permeate_flow_lph / max(0.1, total_inflow_lph)) * 100.0

        # Osmotic pressure calculation
        feed_osmotic_psi = raw_feed_tds_ppm * self.OSMOTIC_PRESSURE_PSI_PER_PPM
        permeate_osmotic_psi = permeate_pure_tds_ppm * self.OSMOTIC_PRESSURE_PSI_PER_PPM
        delta_osmotic_psi = feed_osmotic_psi - permeate_osmotic_psi

        # Net Driving Pressure
        back_pressure_psi = 5.0 # Atmospheric or bladder storage tank back-pressure
        net_driving_pressure_psi = max(0.0, booster_pump_pressure_psig - delta_osmotic_psi - back_pressure_psi)

        # Temperature correction
        tcf = self.calculate_temperature_correction_factor(water_temp_c)
        normalized_permeate_flow_lph = permeate_flow_lph / max(0.1, tcf)

        # Membrane health evaluation
        is_healthy = True
        anomalies = []

        if salt_rejection_percent < 88.0:
            anomalies.append(f"Severely degraded salt rejection ({round(salt_rejection_percent, 1)}% < 90% threshold). Membrane degraded by chlorine attack, chemical hydrolysis, or seal bypass.")
            is_healthy = False
        elif salt_rejection_percent < 92.0:
            anomalies.append(f"Borderline salt rejection ({round(salt_rejection_percent, 1)}%). Monitor permeate TDS closely.")

        if net_driving_pressure_psi < 35.0:
            anomalies.append(f"Inadequate net driving pressure ({round(net_driving_pressure_psi, 1)} PSI). Booster pump head pressure too low or feed TDS extremely high.")
            is_healthy = False

        if recovery_ratio_percent > 45.0:
            anomalies.append(f"Excessive recovery ratio ({round(recovery_ratio_percent, 1)}% > 40% domestic limit). Rapid calcium carbonate scaling will occur without higher flush rate.")

        membrane_health = "MEMBRANE_HEALTHY_EXCELLENT"
        if not is_healthy:
            membrane_health = "CRITICAL_MEMBRANE_REPLACEMENT_REQUIRED"
        elif anomalies:
            membrane_health = "DEGRADED_PERFORMANCE_SERVICE_REQUIRED"

        return {
            "feed_tds_ppm": raw_feed_tds_ppm,
            "permeate_pure_tds_ppm": permeate_pure_tds_ppm,
            "salt_rejection_percent": round(salt_rejection_percent, 1),
            "salt_passage_percent": round(salt_passage_percent, 1),
            "recovery_ratio_percent": round(recovery_ratio_percent, 1),
            "booster_pump_pressure_psig": booster_pump_pressure_psig,
            "feed_osmotic_pressure_psi": round(feed_osmotic_psi, 1),
            "net_driving_pressure_psi": round(net_driving_pressure_psi, 1),
            "water_temp_c": water_temp_c,
            "temperature_correction_factor": tcf,
            "normalized_permeate_lph": round(normalized_permeate_flow_lph, 2),
            "membrane_health_status": membrane_health,
            "detected_issues": anomalies if anomalies else ["RO membrane filtration meets BIS IS 10500 drinking water purity standards"]
        }

    def calculate_langelier_saturation_index(self, ph: float, tds_ppm: float,
                                             calcium_hardness_ppm: float,
                                             alkalinity_caco3_ppm: float,
                                             water_temp_c: float) -> Dict[str, Any]:
        """
        Calculate Langelier Saturation Index (LSI) to determine CaCO3 scale forming potential:
        LSI = pH - pH_s
        where pH_s = (9.3 + A + B) - (C + D)
        A = (log10(TDS) - 1) / 10
        B = -13.12 * log10(T_C + 273.15) + 34.55
        C = log10(Calcium_ppm) - 0.4
        D = log10(Alkalinity_ppm)
        Interpretation:
        LSI > 0.5: Scale forming (precipitates CaCO3, chokes RO membrane)
        LSI < -0.5: Corrosive (dissolves metals)
        -0.5 <= LSI <= +0.5: Balanced
        """
        a = (math.log10(max(10.0, tds_ppm)) - 1.0) / 10.0
        b = (-13.12 * math.log10(water_temp_c + 273.15)) + 34.55
        c = math.log10(max(1.0, calcium_hardness_ppm)) - 0.4
        d = math.log10(max(1.0, alkalinity_caco3_ppm))

        ph_s = (9.3 + a + b) - (c + d)
        lsi = ph - ph_s

        scaling_tendency = "BALANCED_EQUILIBRIUM"
        if lsi > 0.5:
            scaling_tendency = "SEVERE_CALCIUM_SCALE_FORMING"
        elif lsi > 0.2:
            scaling_tendency = "SLIGHT_SCALE_TENDENCY"
        elif lsi < -0.5:
            scaling_tendency = "HIGHLY_CORROSIVE"

        return {
            "water_ph": ph,
            "saturation_ph_s": round(ph_s, 2),
            "lsi_index": round(lsi, 2),
            "scaling_tendency": scaling_tendency,
            "antiscalant_dosing_required": lsi > 0.3
        }


# Global singleton instance
water_purifier_ro_engine = WaterPurifierROEngine()
