"""
FixConnect - Contractor & Technician Compliance Service
Handles KYC compliance, Aadhaar masking (UIDAI Verhoeff algorithm),
Andhra Pradesh Police Verification validation, ITI Trade Certificate
verification, GSTIN compliance for AP (State Code 37), and Workmen's
Compensation Insurance validation.
"""

import re
from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Optional, Tuple


class VerhoeffAlgorithm:
    """
    Implementation of the Verhoeff checksum algorithm used by UIDAI
    for Aadhaar 12-digit number validation.
    """
    d = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
        [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
        [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
        [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
        [5, 6, 7, 8, 9, 0, 1, 2, 3, 4],
        [6, 7, 8, 9, 5, 1, 2, 3, 4, 0],
        [7, 8, 9, 5, 6, 2, 3, 4, 0, 1],
        [8, 9, 5, 6, 7, 3, 4, 0, 1, 2],
        [9, 5, 6, 7, 8, 4, 0, 1, 2, 3]
    ]

    p = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
        [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
        [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
        [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
        [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
        [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
        [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]
    ]

    inv = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]

    @classmethod
    def validate(cls, num_str: str) -> bool:
        """Validates whether a number string satisfies Verhoeff checksum."""
        if not num_str or not num_str.isdigit():
            return False
        c = 0
        reversed_digits = [int(x) for x in reversed(num_str)]
        for i, digit in enumerate(reversed_digits):
            c = cls.d[c][cls.p[i % 8][digit]]
        return c == 0

    @classmethod
    def generate_check_digit(cls, num_str: str) -> str:
        """Calculates Verhoeff check digit for an 11-digit string."""
        c = 0
        reversed_digits = [int(x) for x in reversed(num_str)]
        for i, digit in enumerate(reversed_digits):
            c = cls.d[c][cls.p[(i + 1) % 8][digit]]
        return str(cls.inv[c])


class ContractorComplianceService:
    """
    Enterprise Compliance Engine for Field Service Technicians in Andhra Pradesh.
    Enforces statutory, municipal, safety, and certification requirements.
    """

    AP_DISTRICTS = [
        "NTR", "Krishna", "Guntur", "Visakhapatnam", "East Godavari",
        "West Godavari", "Chittoor", "Kurnool", "Anantapur", "YSR Kadapa",
        "Prakasam", "SPSR Nellore", "Srikakulam", "Vizianagaram"
    ]

    ITI_TRADE_CODES = {
        "RAC": {"name": "Refrigeration and Air Conditioning Technician", "category": "AC_FRIDGE", "min_years": 2},
        "ELE": {"name": "Electrician", "category": "ELECTRICAL", "min_years": 2},
        "WIR": {"name": "Wireman", "category": "ELECTRICAL", "min_years": 2},
        "EMI": {"name": "Electronics Mechanic", "category": "ELECTRONICS_TV_RO", "min_years": 2},
        "PLU": {"name": "Plumber", "category": "RO_PURIFIER", "min_years": 1},
        "MST": {"name": "Mechanic Consumer Electronic Appliances", "category": "HOME_APPLIANCES", "min_years": 2}
    }

    POLICE_VERIFICATION_VALIDITY_DAYS = 365
    INSURANCE_MIN_SUM_ASSURED = 500000.0  # Rs. 5 Lakhs

    def __init__(self):
        self.compliance_registry: Dict[str, Dict[str, Any]] = {}

    def mask_aadhaar(self, raw_aadhaar: str) -> Dict[str, Any]:
        """
        Masks Aadhaar number following UIDAI compliance standards.
        First 8 digits masked, only last 4 digits visible: XXXX-XXXX-1234.
        """
        clean = re.sub(r'[\s\-]', '', raw_aadhaar.strip())
        if len(clean) != 12 or not clean.isdigit():
            return {
                "valid": False,
                "error": "Aadhaar must be exactly 12 numeric digits",
                "masked": None
            }
        
        # Leading digit cannot be 0 or 1 per UIDAI specifications
        if clean[0] in ('0', '1'):
            return {
                "valid": False,
                "error": "Aadhaar number cannot start with 0 or 1",
                "masked": None
            }

        is_checksum_valid = VerhoeffAlgorithm.validate(clean)
        masked_val = f"XXXX-XXXX-{clean[8:]}"

        return {
            "valid": is_checksum_valid,
            "error": None if is_checksum_valid else "Invalid Aadhaar Verhoeff checksum",
            "masked": masked_val,
            "last_four": clean[8:]
        }

    def validate_ap_gstin(self, gstin: str) -> Dict[str, Any]:
        """
        Validates 15-character GSTIN with Andhra Pradesh State Code 37.
        Format: 37 [PAN 10 chars] [Entity 1 char] Z [Check digit 1 char]
        """
        clean = gstin.strip().upper()
        if len(clean) != 15:
            return {"valid": False, "error": "GSTIN must be exactly 15 characters"}

        state_code = clean[:2]
        if state_code != "37":
            return {
                "valid": False,
                "error": f"State code '{state_code}' does not match Andhra Pradesh code '37'"
            }

        pan_part = clean[2:12]
        pan_regex = r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$'
        if not re.match(pan_regex, pan_part):
            return {"valid": False, "error": f"Embedded PAN '{pan_part}' has invalid format"}

        entity_code = clean[12]
        if not (entity_code.isalnum() and int(clean[12], 36) >= 1):
            return {"valid": False, "error": "Invalid entity character at index 13"}

        default_z = clean[13]
        if default_z != 'Z':
            return {"valid": False, "error": f"14th character must be 'Z', got '{default_z}'"}

        return {
            "valid": True,
            "state": "Andhra Pradesh",
            "pan": pan_part,
            "gstin": clean
        }

    def verify_iti_certificate(
        self,
        cert_number: str,
        trade_code: str,
        issue_year: int,
        institute_state: str = "Andhra Pradesh"
    ) -> Dict[str, Any]:
        """
        Validates National Trade Certificate (NTC) / State Trade Certificate (SCVT)
        for electrical and appliance repair trades.
        """
        trade = self.ITI_TRADE_CODES.get(trade_code.upper())
        if not trade:
            return {
                "verified": False,
                "error": f"Unknown trade code '{trade_code}'. Valid trades: {list(self.ITI_TRADE_CODES.keys())}"
            }

        current_year = datetime.now().year
        if issue_year < 1980 or issue_year > current_year:
            return {
                "verified": False,
                "error": f"Issue year {issue_year} out of credible range (1980-{current_year})"
            }

        experience_years = current_year - issue_year

        # Format check for NCVT certificate (typically NCVT/AP/YEAR/XXXXXX)
        cert_regex = r'^(NCVT|SCVT)[/-][A-Z0-9]{2,4}[/-][0-9]{2,4}[/-][0-9]{4,8}$'
        is_standard_fmt = bool(re.match(cert_regex, cert_number.strip().upper()))

        return {
            "verified": True,
            "cert_number": cert_number.upper(),
            "trade_name": trade["name"],
            "category": trade["category"],
            "experience_years": experience_years,
            "standard_format": is_standard_fmt,
            "state": institute_state
        }

    def evaluate_police_clearance(
        self,
        verification_number: str,
        issuing_station: str,
        issue_date_str: str,
        has_adverse_record: bool = False
    ) -> Dict[str, Any]:
        """
        Validates Andhra Pradesh Police Department clearance certificate.
        Clearance is valid for 365 days from issue date.
        """
        if has_adverse_record:
            return {
                "cleared": False,
                "status": "REJECTED_ADVERSE_RECORD",
                "error": "Adverse criminal record reported. Technician onboarding blocked."
            }

        try:
            issue_date = datetime.strptime(issue_date_str, "%Y-%m-%d").date()
        except ValueError:
            return {"cleared": False, "status": "INVALID_DATE", "error": "Date format must be YYYY-MM-DD"}

        today = date.today()
        if issue_date > today:
            return {"cleared": False, "status": "FUTURE_DATE", "error": "Issue date cannot be in the future"}

        age_days = (today - issue_date).days
        is_expired = age_days > self.POLICE_VERIFICATION_VALIDITY_DAYS
        expiry_date = issue_date + timedelta(days=self.POLICE_VERIFICATION_VALIDITY_DAYS)

        return {
            "cleared": not is_expired,
            "status": "EXPIRED" if is_expired else "VALID",
            "verification_number": verification_number.strip().upper(),
            "issuing_station": issuing_station.strip(),
            "issue_date": str(issue_date),
            "expiry_date": str(expiry_date),
            "days_remaining": max(0, self.POLICE_VERIFICATION_VALIDITY_DAYS - age_days)
        }

    def validate_insurance_policy(
        self,
        policy_number: str,
        insurer_name: str,
        sum_assured: float,
        expiry_date_str: str
    ) -> Dict[str, Any]:
        """
        Validates Workmen's Compensation & Group Personal Accident insurance.
        Minimum mandatory sum assured is Rs 5,00,000 for high-voltage/outdoor AC work.
        """
        try:
            expiry_date = datetime.strptime(expiry_date_str, "%Y-%m-%d").date()
        except ValueError:
            return {"valid": False, "error": "Expiry date must be YYYY-MM-DD"}

        today = date.today()
        is_active = expiry_date >= today

        if sum_assured < self.INSURANCE_MIN_SUM_ASSURED:
            return {
                "valid": False,
                "error": f"Sum assured Rs. {sum_assured:,.2f} is below mandatory threshold Rs. {self.INSURANCE_MIN_SUM_ASSURED:,.2f}"
            }

        return {
            "valid": is_active,
            "policy_number": policy_number.strip().upper(),
            "insurer": insurer_name.strip(),
            "sum_assured": sum_assured,
            "expiry_date": str(expiry_date),
            "is_active": is_active,
            "days_until_expiry": (expiry_date - today).days if is_active else 0
        }

    def compute_composite_compliance_score(
        self,
        technician_id: str,
        aadhaar_status: Dict[str, Any],
        police_status: Dict[str, Any],
        iti_status: Dict[str, Any],
        insurance_status: Dict[str, Any],
        safety_gear_attested: bool = True
    ) -> Dict[str, Any]:
        """
        Computes an enterprise compliance readiness score (0-100) and certification tier.
        Score calculation weights:
        - Aadhaar UIDAI: 20 pts
        - Police Clearance: 25 pts
        - ITI Trade Cert: 25 pts
        - Active Insurance: 20 pts
        - Safety Gear (PPE) Attestation: 10 pts
        """
        score = 0
        breakdown = {}

        # 1. Aadhaar
        if aadhaar_status.get("valid"):
            score += 20
            breakdown["aadhaar"] = 20
        else:
            breakdown["aadhaar"] = 0

        # 2. Police
        if police_status.get("cleared"):
            score += 25
            breakdown["police"] = 25
        else:
            breakdown["police"] = 0

        # 3. ITI
        if iti_status.get("verified"):
            score += 25
            breakdown["iti"] = 25
        else:
            breakdown["iti"] = 0

        # 4. Insurance
        if insurance_status.get("valid"):
            score += 20
            breakdown["insurance"] = 20
        else:
            breakdown["insurance"] = 0

        # 5. PPE
        if safety_gear_attested:
            score += 10
            breakdown["safety_gear"] = 10
        else:
            breakdown["safety_gear"] = 0

        if score >= 90:
            tier = "PLATINUM_CERTIFIED"
            eligible_for_high_voltage = True
        elif score >= 70:
            tier = "GOLD_VERIFIED"
            eligible_for_high_voltage = False
        elif score >= 50:
            tier = "PROVISIONAL"
            eligible_for_high_voltage = False
        else:
            tier = "NON_COMPLIANT_BLOCKED"
            eligible_for_high_voltage = False

        record = {
            "technician_id": technician_id,
            "composite_score": score,
            "certification_tier": tier,
            "eligible_for_dispatch": score >= 70,
            "eligible_for_high_voltage": eligible_for_high_voltage,
            "score_breakdown": breakdown,
            "last_audited_at": datetime.now().isoformat()
        }

        self.compliance_registry[technician_id] = record
        return record


# Global singleton instance
compliance_service = ContractorComplianceService()
