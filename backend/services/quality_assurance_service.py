"""
FixConnect - Quality Assurance & Technician Skill Matrix Service
Enforces mandatory post-repair technical checklists, evaluates First-Time-Fix-Rate (FTFR),
manages technician promotion skill matrix tiers (Apprentice to Master Engineer),
and triggers automated retraining audits upon repeat defects.
"""

from datetime import datetime, date
from typing import Dict, List, Any, Optional, Tuple


class QualityAssuranceService:
    """
    Field Quality Inspection and Technician Technical Advancement Engine.
    Ensures work meets national BIS/NCVT engineering standards across Andhra Pradesh.
    """

    # Mandatory 5-Point Quality Checklists per Appliance Category
    QUALITY_CHECKLISTS = {
        "AIR_CONDITIONER": [
            {"item_id": "AC_Q1", "desc": "Refrigerant suction pressure verified with calibrated manifold (115-135 PSI for R32)", "mandatory": True},
            {"item_id": "AC_Q2", "desc": "Temperature differential Delta T (Supply vs Return) >= 9.0°C achieved", "mandatory": True},
            {"item_id": "AC_Q3", "desc": "Condensate water drain line gravity flow verified without leakage", "mandatory": True},
            {"item_id": "AC_Q4", "desc": "All brass flare nuts torqued to manufacturer specifications", "mandatory": True},
            {"item_id": "AC_Q5", "desc": "Customer living area and indoor unit plastics wiped clean", "mandatory": True}
        ],
        "REFRIGERATOR": [
            {"item_id": "REF_Q1", "desc": "Capillary tube and filter drier brazing joints leak tested with bubble soap", "mandatory": True},
            {"item_id": "REF_Q2", "desc": "Magnetic door gasket seal checked with paper slip retention test", "mandatory": True},
            {"item_id": "REF_Q3", "desc": "Defrost heating cycle and bimetal thermal cutoff verified", "mandatory": True},
            {"item_id": "REF_Q4", "desc": "Compressor running current within nameplate amp rating (±10%)", "mandatory": True},
            {"item_id": "REF_Q5", "desc": "Internal food shelves sanitized and deodorized", "mandatory": True}
        ],
        "WASHING_MACHINE": [
            {"item_id": "WM_Q1", "desc": "Spin cycle vibration test passed at 1000+ RPM without tub banging", "mandatory": True},
            {"item_id": "WM_Q2", "desc": "Drain pump discharge time < 90 seconds for complete drum evacuation", "mandatory": True},
            {"item_id": "WM_Q3", "desc": "Water inlet solenoid shut-off verified without dripping when powered off", "mandatory": True},
            {"item_id": "WM_Q4", "desc": "Tub ground bonding wire continuity verified with multimeter (<0.5 ohm)", "mandatory": True},
            {"item_id": "WM_Q5", "desc": "Drum door rubber bellows seal clean and free of lint residue", "mandatory": True}
        ]
    }

    # Skill Matrix Progression Criteria
    SKILL_TIERS = {
        "APPRENTICE": {"min_jobs": 0, "min_ftfr": 0.80, "badge": "Level 1: Apprentice Technician"},
        "CERTIFIED_SPECIALIST": {"min_jobs": 50, "min_ftfr": 0.90, "badge": "Level 2: Certified Specialist"},
        "SENIOR_LEAD": {"min_jobs": 200, "min_ftfr": 0.94, "badge": "Level 3: Senior Field Lead"},
        "MASTER_ENGINEER": {"min_jobs": 500, "min_ftfr": 0.97, "badge": "Level 4: Master Diagnostics Engineer"}
    }

    def __init__(self):
        self.qa_audit_records: Dict[int, Dict[str, Any]] = {}

    def audit_post_repair_checklist(
        self,
        booking_id: int,
        technician_id: int,
        appliance_type: str,
        checklist_responses: Dict[str, bool],
        measured_delta_t: Optional[float] = None,
        measured_amps: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Validates whether all mandatory engineering checks were performed before job signoff.
        """
        category = appliance_type.upper()
        standards = self.QUALITY_CHECKLISTS.get(category, self.QUALITY_CHECKLISTS["AIR_CONDITIONER"])

        failed_mandatory = []
        passed_count = 0

        for item in standards:
            item_id = item["item_id"]
            is_checked = checklist_responses.get(item_id, False)
            if is_checked:
                passed_count += 1
            else:
                if item["mandatory"]:
                    failed_mandatory.append(item["desc"])

        is_qa_passed = len(failed_mandatory) == 0
        compliance_pct = round((passed_count / len(standards)) * 100.0, 1)

        record = {
            "booking_id": booking_id,
            "technician_id": technician_id,
            "appliance_type": category,
            "passed": is_qa_passed,
            "compliance_score_percent": compliance_pct,
            "failed_checks": failed_mandatory,
            "measured_delta_t": measured_delta_t,
            "measured_amps": measured_amps,
            "audited_at": datetime.now().isoformat()
        }

        self.qa_audit_records[booking_id] = record
        return record

    def evaluate_technician_skill_tier(
        self,
        technician_id: int,
        total_completed_jobs: int,
        first_time_fix_rate: float,
        repeat_defects_count: int
    ) -> Dict[str, Any]:
        """
        Computes technician engineering rank based on FTFR and completed volume.
        High defect counts trigger mandatory retraining flags.
        """
        tier = "APPRENTICE"

        if total_completed_jobs >= 500 and first_time_fix_rate >= 0.97:
            tier = "MASTER_ENGINEER"
        elif total_completed_jobs >= 200 and first_time_fix_rate >= 0.94:
            tier = "SENIOR_LEAD"
        elif total_completed_jobs >= 50 and first_time_fix_rate >= 0.90:
            tier = "CERTIFIED_SPECIALIST"

        requires_retraining = (repeat_defects_count >= 3) or (first_time_fix_rate < 0.85 and total_completed_jobs > 20)

        return {
            "technician_id": technician_id,
            "current_tier": tier,
            "badge_title": self.SKILL_TIERS[tier]["badge"],
            "total_jobs": total_completed_jobs,
            "first_time_fix_rate_pct": round(first_time_fix_rate * 100, 1),
            "repeat_defects_count": repeat_defects_count,
            "retraining_required": requires_retraining,
            "eligible_for_master_bonus": tier == "MASTER_ENGINEER"
        }


# Global singleton instance
quality_assurance_service = QualityAssuranceService()
