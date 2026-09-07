"""
FixConnect - Granular Pricing & Labor Rate Card Calculator
Provides standard labor pricing across 6 appliance categories, specialized
surcharges (gas brazing, micro-soldering, emergency night rates), GST SAC 998717
tax breakdowns, and localized Vijayawada surge adjustments.
"""

from datetime import datetime, time
from typing import Dict, List, Any, Optional, Tuple


class PricingCalculatorService:
    """
    Standard Labor and Material Pricing Engine for Andhra Pradesh.
    Enforces transparent pricing, eliminates hidden technician overcharges,
    and calculates compliant GST (18% for Maintenance and Repair Services).
    """

    # SAC Code for Appliance Maintenance and Repair Services
    SAC_CODE = "998717"
    GST_RATE = 0.18  # 9% CGST + 9% SGST for intrastate Andhra Pradesh services

    # Standard Diagnostic Base Fee (Waived if repair service is availed)
    STANDARD_DIAGNOSTIC_FEE = 199.0

    # Labor Rate Cards by Appliance Category and Repair Complexity
    LABOR_RATE_CARDS = {
        "AIR_CONDITIONER": {
            "ROUTINE_WASH_SERVICE": {"labor": 499.0, "time_mins": 45, "description": "Foam wash indoor unit, coil comb, outdoor condenser blow"},
            "JET_PUMP_DEEP_CLEAN": {"labor": 899.0, "time_mins": 75, "description": "High-pressure jet wash disassembly and drain tray sanitize"},
            "COPPER_PIPE_FLARING": {"labor": 350.0, "time_mins": 30, "description": "Flaring joint preparation, brass nut replacement"},
            "NITROGEN_LEAK_TESTING": {"labor": 650.0, "time_mins": 60, "description": "High pressure nitrogen holding test up to 350 PSI"},
            "GAS_BRAZING_COPPER": {"labor": 750.0, "time_mins": 60, "description": "Oxy-acetylene torch brazing with silver alloy rod"},
            "REFRIGERANT_RECHARGE": {"labor": 1200.0, "time_mins": 90, "description": "System vacuuming to 500 microns and gas charge"},
            "PCB_MICRO_SOLDERING": {"labor": 1400.0, "time_mins": 90, "description": "Component-level inverter IPM / IGBT / optocoupler repair"},
            "BLOWER_MOTOR_REPLACEMENT": {"labor": 600.0, "time_mins": 45, "description": "Indoor cross-flow blower motor and bushing swap"}
        },
        "REFRIGERATOR": {
            "THERMOSTAT_REPLACEMENT": {"labor": 350.0, "time_mins": 30, "description": "Bimetal defrost sensor / mechanical thermostat replacement"},
            "DEFROST_HEATER_REPAIR": {"labor": 450.0, "time_mins": 40, "description": "Defrost heating element and thermal fuse replacement"},
            "COMPRESSOR_RELAY_OLP": {"labor": 350.0, "time_mins": 30, "description": "PTC starter relay and overload protector replacement"},
            "SEALED_SYSTEM_EVACUATION": {"labor": 1100.0, "time_mins": 90, "description": "Capillary flush, filter drier replacement, vacuum pull"},
            "COMPRESSOR_REPLACEMENT": {"labor": 1600.0, "time_mins": 120, "description": "De-brazing old unit, mounting new compressor, brazing lines"}
        },
        "WASHING_MACHINE": {
            "DRAIN_PUMP_SERVICE": {"labor": 399.0, "time_mins": 35, "description": "Drain lint cleanout, impeller debris extraction or pump replacement"},
            "INLET_VALVE_REPAIR": {"labor": 350.0, "time_mins": 30, "description": "Solenoid valve coil testing and diaphragm replacement"},
            "DRUM_BEARING_OVERHAUL": {"labor": 1500.0, "time_mins": 150, "description": "Front load tub disassembly, spider arm inspect, dual bearing press"},
            "SUSPENSION_SPRING_RODS": {"labor": 550.0, "time_mins": 45, "description": "Top load anti-vibration hydraulic damper rod replacement (set of 4)"},
            "MOTOR_CARBON_BRUSHES": {"labor": 450.0, "time_mins": 40, "description": "Universal motor carbon brush seat replacement"}
        },
        "RO_PURIFIER": {
            "FILTER_CARTRIDGE_SWAP": {"labor": 250.0, "time_mins": 25, "description": "Sediment, pre-carbon, post-carbon filter replacement"},
            "RO_MEMBRANE_INSTALL": {"labor": 350.0, "time_mins": 30, "description": "Membrane vessel de-scale, 75/100 GPD membrane installation"},
            "BOOSTER_PUMP_REPAIR": {"labor": 450.0, "time_mins": 40, "description": "Booster pump diaphragm, pressure head, or pump motor replacement"},
            "SV_VALVE_SMPS_REPAIR": {"labor": 300.0, "time_mins": 30, "description": "Solenoid valve or 24V DC SMPS power adapter replacement"}
        },
        "MICROWAVE": {
            "MAGNETRON_REPLACEMENT": {"labor": 600.0, "time_mins": 45, "description": "High-voltage magnetron replacement and wave-guide cover fit"},
            "HV_CAPACITOR_DIODE": {"labor": 450.0, "time_mins": 35, "description": "High voltage capacitor discharge, testing, diode swap"},
            "DOOR_INTERLOCK_SWITCH": {"labor": 350.0, "time_mins": 30, "description": "Microswitch alignment and door latch lever adjustment"}
        },
        "TELEVISION": {
            "BACKLIGHT_LED_REPAIR": {"labor": 1200.0, "time_mins": 90, "description": "Optical diffuser lift, LED array strip testing and replacement"},
            "MOTHERBOARD_REPAIR": {"labor": 1100.0, "time_mins": 75, "description": "Mainboard power rail diagnosis, EEPROM firmware re-flash"},
            "SMPS_POWER_BOARD": {"labor": 750.0, "time_mins": 50, "description": "MOSFET, bridge rectifier, smoothing capacitor replacement"}
        }
    }

    # Refrigerant Material Cost per Gram (Vijayawada Market Rates)
    REFRIGERANT_PER_GRAM = {
        "R32": 1.20,       # Rs 1.20 per gram (Eco-friendly, flammable)
        "R410A": 1.45,     # Rs 1.45 per gram (Blended gas, requires liquid charging)
        "R134a": 0.95,     # Rs 0.95 per gram (Automotive & Domestic Fridges)
        "R600a": 1.80,     # Rs 1.80 per gram (Isobutane, requires spark-proof tools)
        "R22": 2.10        # Rs 2.10 per gram (Legacy HCFC, phase-out premium)
    }

    def calculate_refrigerant_cost(self, gas_type: str, quantity_grams: float) -> Dict[str, Any]:
        """Calculates refrigerant gas material cost based on grams charged."""
        upper_gas = gas_type.upper().strip()
        rate_per_gram = self.REFRIGERANT_PER_GRAM.get(upper_gas, 1.30)
        base_cost = round(rate_per_gram * quantity_grams, 2)
        gst_amount = round(base_cost * self.GST_RATE, 2)
        total_cost = round(base_cost + gst_amount, 2)

        return {
            "gas_type": upper_gas,
            "quantity_grams": quantity_grams,
            "rate_per_gram": rate_per_gram,
            "base_cost": base_cost,
            "gst_rate_percent": 18,
            "gst_amount": gst_amount,
            "total_gas_cost": total_cost
        }

    def check_night_emergency_surge(self, request_dt: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Calculates emergency night rate surcharge for appointments between 20:00 and 06:00.
        Night surcharge is a flat Rs 200 to compensate technicians for emergency travel.
        """
        now = request_dt or datetime.now()
        cur_time = now.time()
        is_night = cur_time >= time(20, 0) or cur_time < time(6, 0)

        surcharge = 200.0 if is_night else 0.0
        return {
            "is_night_shift": is_night,
            "current_hour": cur_time.hour,
            "emergency_surcharge": surcharge,
            "reason": "Vijayawada Night Safety & Emergency Transport Surcharge" if is_night else "Standard Daylight Hours"
        }

    def compute_service_quotation(
        self,
        category: str,
        repair_code: str,
        parts_cost: float = 0.0,
        refrigerant_gas: Optional[str] = None,
        refrigerant_grams: float = 0.0,
        is_repeat_warranty_visit: bool = False,
        request_dt: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Computes comprehensive, itemized, GST-compliant customer quotation.
        Under 30-Day Warranty, Labor and Diagnostic fees are exactly Rs. 0.00!
        """
        cat_upper = category.upper().strip()
        rate_card = self.LABOR_RATE_CARDS.get(cat_upper, {})
        service_info = rate_card.get(repair_code.upper().strip())

        if not service_info:
            # Fallback default intermediate labor
            labor_base = 450.0
            labor_desc = "Standard Diagnostic & Repair Labor"
            est_mins = 45
        else:
            labor_base = service_info["labor"]
            labor_desc = service_info["description"]
            est_mins = service_info["time_mins"]

        # Gas cost calculation
        gas_info = None
        gas_base = 0.0
        if refrigerant_gas and refrigerant_grams > 0:
            gas_info = self.calculate_refrigerant_cost(refrigerant_gas, refrigerant_grams)
            gas_base = gas_info["base_cost"]

        # Surge / Night surcharge
        surge_info = self.check_night_emergency_surge(request_dt)
        night_surge = surge_info["emergency_surcharge"]

        # Warranty zeroing logic
        if is_repeat_warranty_visit:
            labor_base = 0.0
            diagnostic_fee = 0.0
            night_surge = 0.0
            warranty_applied = True
            notes = "30-Day FixConnect Guarantee Applied: 100% Free Labor & Zero Diagnostic Visit Fee"
        else:
            diagnostic_fee = 0.0  # Waived when service is booked
            warranty_applied = False
            notes = "Standard Transparent Pricing with GST SAC 998717 Compliance"

        taxable_labor = labor_base + night_surge
        taxable_materials = parts_cost + gas_base
        total_taxable = round(taxable_labor + taxable_materials, 2)

        # 18% GST calculation (9% CGST + 9% SGST for Andhra Pradesh)
        cgst_9 = round(total_taxable * 0.09, 2)
        sgst_9 = round(total_taxable * 0.09, 2)
        total_gst = round(cgst_9 + sgst_9, 2)
        grand_total = round(total_taxable + total_gst, 2)

        return {
            "category": cat_upper,
            "repair_code": repair_code,
            "description": labor_desc,
            "estimated_duration_minutes": est_mins,
            "sac_code": self.SAC_CODE,
            "is_warranty_revisit": warranty_applied,
            "breakdown": {
                "labor_charges": labor_base,
                "night_emergency_surge": night_surge,
                "parts_materials_cost": parts_cost,
                "refrigerant_gas_cost": gas_base,
                "subtotal_taxable": total_taxable,
                "cgst_9_percent": cgst_9,
                "sgst_9_percent": sgst_9,
                "total_gst_18_percent": total_gst,
                "grand_total": grand_total
            },
            "refrigerant_details": gas_info,
            "surge_details": surge_info,
            "notes": notes
        }


# Global singleton instance
pricing_calculator_service = PricingCalculatorService()
