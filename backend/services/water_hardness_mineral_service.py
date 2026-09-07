"""
FixConnect - Vijayawada Water Hardness, Mineral Index & Scale Deposition Service
==================================================================================
Water chemistry analytics engine modeling municipal Krishna River supply, ground borewell
turbidity, and Total Dissolved Solids (TDS) across Vijayawada Municipal Corporation (VMC).

Calculates:
- Langelier Saturation Index (LSI): LSI = pH - pHs
- Ryznar Stability Index (RSI): RSI = 2 * pHs - pH
- Calcium Carbonate (CaCO3) Scale Deposition Rate (mg/hour) on Geyser Heating Elements
- Detergent Saponification Efficiency & Surfactant Loss in Washing Machines
- Automated Descaling Cycle Recommendation & Sacrificial Magnesium Anode Rod Depletion
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class WaterHardnessCategory(str, Enum):
    SOFT = "SOFT"                       # 0 - 60 ppm CaCO3
    MODERATELY_HARD = "MODERATELY_HARD" # 61 - 120 ppm CaCO3
    HARD = "HARD"                       # 121 - 180 ppm CaCO3
    VERY_HARD = "VERY_HARD"             # > 180 ppm CaCO3 (Severe scaling)


class ScalingTendency(str, Enum):
    CORROSIVE = "CORROSIVE"             # LSI < -0.5 (Acidic / pipe pitting)
    BALANCED = "BALANCED"               # -0.5 <= LSI <= +0.5 (Safe water)
    MILD_SCALING = "MILD_SCALING"       # +0.5 < LSI <= +1.5
    HEAVY_SCALING = "HEAVY_SCALING"     # LSI > +1.5 (Rapid limescale encrustation)


@dataclass
class WardWaterProfile:
    ward_id: int
    locality_name: str
    primary_water_source: str  # 'KRISHNA_RIVER_MUNICIPAL', 'BOREWELL_DEEP_AQUIFER', 'MIXED'
    avg_tds_ppm: float
    avg_ph: float
    calcium_hardness_mg_l: float
    magnesium_hardness_mg_l: float
    total_alkalinity_mg_l: float
    temperature_celsius: float


@dataclass
class ApplianceScaleDiagnostic:
    ward_id: int
    appliance_type: str
    tds_ppm: float
    water_hardness: WaterHardnessCategory
    langelier_saturation_index: float
    ryznar_stability_index: float
    scaling_tendency: ScalingTendency
    detergent_efficiency_pct: float
    estimated_scale_buildup_grams_per_month: float
    recommended_descaling_frequency_days: int
    anode_rod_wear_life_months: int
    action_advisory: str


class WaterHardnessMineralService:
    """
    Evaluates water mineral scaling impact on appliances across Vijayawada wards.
    Helps customer service technicians diagnose geyser heating coil burnouts and washing machine drum seizures.
    """

    # VMC Ward Water Chemistry Database
    WARD_WATER_PROFILES: Dict[int, WardWaterProfile] = {
        8: WardWaterProfile(  # Patamata
            ward_id=8,
            locality_name="Patamata Commercial",
            primary_water_source="MIXED",
            avg_tds_ppm=420.0,
            avg_ph=7.8,
            calcium_hardness_mg_l=180.0,
            magnesium_hardness_mg_l=65.0,
            total_alkalinity_mg_l=195.0,
            temperature_celsius=28.0
        ),
        10: WardWaterProfile( # Auto Nagar
            ward_id=10,
            locality_name="Auto Nagar Industrial",
            primary_water_source="BOREWELL_DEEP_AQUIFER",
            avg_tds_ppm=680.0,
            avg_ph=8.1,
            calcium_hardness_mg_l=260.0,
            magnesium_hardness_mg_l=95.0,
            total_alkalinity_mg_l=240.0,
            temperature_celsius=29.0
        ),
        14: WardWaterProfile( # Gunadala
            ward_id=14,
            locality_name="Gunadala North",
            primary_water_source="KRISHNA_RIVER_MUNICIPAL",
            avg_tds_ppm=210.0,
            avg_ph=7.4,
            calcium_hardness_mg_l=95.0,
            magnesium_hardness_mg_l=35.0,
            total_alkalinity_mg_l=120.0,
            temperature_celsius=27.5
        ),
        22: WardWaterProfile( # Governorpet
            ward_id=22,
            locality_name="Governorpet Old Town",
            primary_water_source="KRISHNA_RIVER_MUNICIPAL",
            avg_tds_ppm=190.0,
            avg_ph=7.3,
            calcium_hardness_mg_l=85.0,
            magnesium_hardness_mg_l=30.0,
            total_alkalinity_mg_l=110.0,
            temperature_celsius=27.0
        ),
        26: WardWaterProfile( # One Town
            ward_id=26,
            locality_name="One Town Durga Ghat",
            primary_water_source="KRISHNA_RIVER_MUNICIPAL",
            avg_tds_ppm=185.0,
            avg_ph=7.2,
            calcium_hardness_mg_l=80.0,
            magnesium_hardness_mg_l=28.0,
            total_alkalinity_mg_l=105.0,
            temperature_celsius=27.0
        ),
        29: WardWaterProfile( # Bhavanipuram
            ward_id=29,
            locality_name="Bhavanipuram West",
            primary_water_source="MIXED",
            avg_tds_ppm=340.0,
            avg_ph=7.6,
            calcium_hardness_mg_l=145.0,
            magnesium_hardness_mg_l=50.0,
            total_alkalinity_mg_l=160.0,
            temperature_celsius=28.0
        )
    }

    def classify_hardness(self, total_hardness_mg_l: float) -> WaterHardnessCategory:
        """Classifies water hardness by standard USGS scale."""
        if total_hardness_mg_l <= 60.0:
            return WaterHardnessCategory.SOFT
        elif total_hardness_mg_l <= 120.0:
            return WaterHardnessCategory.MODERATELY_HARD
        elif total_hardness_mg_l <= 180.0:
            return WaterHardnessCategory.HARD
        else:
            return WaterHardnessCategory.VERY_HARD

    def calculate_langelier_saturation_index(
        self,
        tds_ppm: float,
        temp_c: float,
        calcium_mg_l: float,
        alkalinity_mg_l: float,
        ph: float
    ) -> Tuple[float, float]:
        """
        Calculates LSI and pHs using the standard Carrier-Langelier formula:
        pHs = (9.3 + A + B) - (C + D)
        where:
        A = (log10(TDS) - 1) / 10
        B = -13.12 * log10(T_C + 273) + 34.55
        C = log10(Ca as CaCO3) - 0.4
        D = log10(Total Alkalinity as CaCO3)
        LSI = pH - pHs
        """
        tds = max(10.0, tds_ppm)
        ca = max(1.0, calcium_mg_l)
        alk = max(1.0, alkalinity_mg_l)
        t_k = temp_c + 273.15

        factor_a = (math.log10(tds) - 1.0) / 10.0
        factor_b = (-13.12 * math.log10(t_k)) + 34.55
        factor_c = math.log10(ca) - 0.4
        factor_d = math.log10(alk)

        p_hs = (9.3 + factor_a + factor_b) - (factor_c + factor_d)
        lsi = ph - p_hs

        return round(lsi, 2), round(p_hs, 2)

    def calculate_ryznar_stability_index(self, ph: float, p_hs: float) -> float:
        """
        Calculates Ryznar Stability Index (RSI): RSI = 2 * pHs - pH
        RSI < 6.0 indicates heavy scale formation.
        RSI > 7.5 indicates corrosive water.
        """
        rsi = (2.0 * p_hs) - ph
        return round(rsi, 2)

    def evaluate_scaling_tendency(self, lsi: float) -> ScalingTendency:
        """Evaluates precipitation tendency from Langelier Saturation Index."""
        if lsi < -0.5:
            return ScalingTendency.CORROSIVE
        elif lsi <= 0.5:
            return ScalingTendency.BALANCED
        elif lsi <= 1.5:
            return ScalingTendency.MILD_SCALING
        else:
            return ScalingTendency.HEAVY_SCALING

    def diagnose_appliance_water_impact(
        self,
        ward_id: int,
        appliance_type: str = "washing_machine",
        water_temp_override_c: Optional[float] = None
    ) -> ApplianceScaleDiagnostic:
        """
        Diagnoses water hardness impact on washing machines, water heaters, and RO units.
        """
        profile = self.WARD_WATER_PROFILES.get(ward_id)
        if not profile:
            # Fallback to general Vijayawada average
            profile = WardWaterProfile(
                ward_id=ward_id,
                locality_name=f"Ward #{ward_id}",
                primary_water_source="MIXED",
                avg_tds_ppm=380.0,
                avg_ph=7.6,
                calcium_hardness_mg_l=150.0,
                magnesium_hardness_mg_l=55.0,
                total_alkalinity_mg_l=170.0,
                temperature_celsius=28.0
            )

        temp = water_temp_override_c or profile.temperature_celsius
        # For geysers operating temperature is much higher (~60 C) which drastically accelerates scaling
        if "geyser" in appliance_type.lower() or "heater" in appliance_type.lower():
            temp = 60.0

        total_hardness = profile.calcium_hardness_mg_l + profile.magnesium_hardness_mg_l
        hardness_cat = self.classify_hardness(total_hardness)

        lsi, p_hs = self.calculate_langelier_saturation_index(
            tds_ppm=profile.avg_tds_ppm,
            temp_c=temp,
            calcium_mg_l=profile.calcium_hardness_mg_l,
            alkalinity_mg_l=profile.total_alkalinity_mg_l,
            ph=profile.avg_ph
        )

        rsi = self.calculate_ryznar_stability_index(profile.avg_ph, p_hs)
        scaling_tendency = self.evaluate_scaling_tendency(lsi)

        # Washing machine detergent efficiency drops inversely with hardness
        # Saponification loss: Ca2+ binds with fatty acid surfactant
        det_eff = max(40.0, min(100.0, 100.0 - (total_hardness * 0.18)))

        # Limescale buildup estimation
        base_rate = 15.0  # grams/month
        if scaling_tendency == ScalingTendency.HEAVY_SCALING:
            buildup_grams = base_rate * 3.5
            descaling_days = 45
            anode_life_months = 14
            advisory = "High borewell mineral content. Heavy calcium carbonate precipitation. Citric acid descaling required every 45 days."
        elif scaling_tendency == ScalingTendency.MILD_SCALING:
            buildup_grams = base_rate * 1.8
            descaling_days = 90
            anode_life_months = 24
            advisory = "Moderate scaling tendency. Use laundry water softener or monthly drum clean cycle."
        else:
            buildup_grams = base_rate * 0.8
            descaling_days = 180
            anode_life_months = 36
            advisory = "Balanced Krishna River water supply. Low scaling risk. Routine biannual maintenance sufficient."

        return ApplianceScaleDiagnostic(
            ward_id=ward_id,
            appliance_type=appliance_type,
            tds_ppm=profile.avg_tds_ppm,
            water_hardness=hardness_cat,
            langelier_saturation_index=lsi,
            ryznar_stability_index=rsi,
            scaling_tendency=scaling_tendency,
            detergent_efficiency_pct=round(det_eff, 1),
            estimated_scale_buildup_grams_per_month=round(buildup_grams, 1),
            recommended_descaling_frequency_days=descaling_days,
            anode_rod_wear_life_months=anode_life_months,
            action_advisory=advisory
        )
