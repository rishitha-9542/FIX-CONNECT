"""
FIXCONNECT - Transparent Pricing & Tariff Calculation Service (backend/services/pricing_service.py)
Enforces ₹0 booking fee promise, ₹199 doorstep diagnostic fee,
standard labor rate card, and 18% GST (CGST/SGST) compliance.
STRICT ZERO EXTERNAL API DEPENDENCY.
"""

from typing import Dict, List, Optional, Tuple, Any


class LaborComplexity:
    MINOR = "MINOR"          # e.g., Filter cleaning, fuse replacement, loose wire tightening
    MODERATE = "MODERATE"    # e.g., Valve replacement, fan motor replacement, sensor swap
    MAJOR = "MAJOR"          # e.g., Bearing change, PCB board replacement, drain pump replacement
    COMPLEX = "COMPLEX"      # e.g., Compressor replacement, gas brazing, panel repair


# Standardized Labor Rate Card (in INR) across Vijayawada Metro
LABOR_RATE_CARD = {
    "Washing Machine": {
        LaborComplexity.MINOR: 250.0,
        LaborComplexity.MODERATE: 450.0,
        LaborComplexity.MAJOR: 750.0,
        LaborComplexity.COMPLEX: 1200.0
    },
    "Refrigerator": {
        LaborComplexity.MINOR: 250.0,
        LaborComplexity.MODERATE: 450.0,
        LaborComplexity.MAJOR: 800.0,
        LaborComplexity.COMPLEX: 1400.0
    },
    "Air Conditioner": {
        LaborComplexity.MINOR: 350.0,
        LaborComplexity.MODERATE: 600.0,
        LaborComplexity.MAJOR: 950.0,
        LaborComplexity.COMPLEX: 1600.0
    },
    "Television": {
        LaborComplexity.MINOR: 300.0,
        LaborComplexity.MODERATE: 550.0,
        LaborComplexity.MAJOR: 850.0,
        LaborComplexity.COMPLEX: 1500.0
    },
    "Laptop": {
        LaborComplexity.MINOR: 300.0,
        LaborComplexity.MODERATE: 600.0,
        LaborComplexity.MAJOR: 900.0,
        LaborComplexity.COMPLEX: 1400.0
    },
    "Microwave": {
        LaborComplexity.MINOR: 250.0,
        LaborComplexity.MODERATE: 450.0,
        LaborComplexity.MAJOR: 700.0,
        LaborComplexity.COMPLEX: 1100.0
    }
}


class PricingService:
    """
    Core Pricing Calculation & Transparency Engine.
    Ensures strict adherence to FixConnect Consumer Protection rules.
    """

    STRICT_BOOKING_FEE = 0.00
    STRICT_INSPECTION_FEE = 199.00
    GST_RATE_PERCENT = 18.00

    @classmethod
    def get_standard_inspection_fee(cls) -> float:
        """Always returns exactly ₹199 for doorstep diagnostic visit."""
        return cls.STRICT_INSPECTION_FEE

    @classmethod
    def get_booking_fee(cls) -> float:
        """Always returns exactly ₹0 for visit booking."""
        return cls.STRICT_BOOKING_FEE

    @classmethod
    def get_labor_charge(cls, category: str, complexity: str = LaborComplexity.MODERATE) -> float:
        """Looks up fair standardized labor charge from the Vijayawada rate card."""
        category_card = LABOR_RATE_CARD.get(category, LABOR_RATE_CARD["Washing Machine"])
        return category_card.get(complexity, 450.0)

    @classmethod
    def calculate_repair_estimate(
        cls,
        category: str,
        complexity: str,
        parts: Optional[List[Dict[str, Any]]] = None,
        discount_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Calculates a transparent estimate with itemized breakdown:
        Doorstep Inspection (₹199) + Labor + Spare Parts + 18% GST (9% CGST + 9% SGST).
        """
        parts_list = parts or []
        inspection_fee = cls.STRICT_INSPECTION_FEE
        labor_fee = cls.get_labor_charge(category, complexity)

        parts_subtotal = sum(float(p.get('price', 0.0)) * int(p.get('quantity', 1)) for p in parts_list)
        subtotal_before_tax = inspection_fee + labor_fee + parts_subtotal

        # Apply promotional discount if valid
        discount_amount = 0.0
        if discount_code:
            code_upper = discount_code.strip().upper()
            if code_upper == "FIRST50":
                discount_amount = min(50.0, subtotal_before_tax)
            elif code_upper == "VIJAYAWADA100":
                discount_amount = min(100.0, subtotal_before_tax)

        taxable_base = max(0.0, subtotal_before_tax - discount_amount)
        cgst_amount = round(taxable_base * 0.09, 2)
        sgst_amount = round(taxable_base * 0.09, 2)
        total_gst = round(cgst_amount + sgst_amount, 2)
        total_payable = round(taxable_base + total_gst, 2)

        return {
            "booking_fee": cls.STRICT_BOOKING_FEE,
            "inspection_fee": inspection_fee,
            "labor_charge": labor_fee,
            "labor_complexity": complexity,
            "parts_count": len(parts_list),
            "parts_subtotal": round(parts_subtotal, 2),
            "subtotal_pre_tax": round(subtotal_before_tax, 2),
            "discount_applied": round(discount_amount, 2),
            "taxable_value": round(taxable_base, 2),
            "cgst_9_percent": cgst_amount,
            "sgst_9_percent": sgst_amount,
            "total_gst_18_percent": total_gst,
            "grand_total": total_payable,
            "pricing_policy": "Guaranteed transparent pricing with zero surprise charges."
        }
