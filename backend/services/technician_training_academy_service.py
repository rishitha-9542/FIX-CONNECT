"""
FixConnect - Technician Training Academy & Certification Service
Provides technical upskilling curriculum across Inverter HVAC, PCB micro-soldering,
hydrocarbon R32/R600a safety, front-load washer overhaul, and electronic quiz assessments.
"""

from datetime import datetime, date
from typing import Dict, List, Any, Optional, Tuple


class TechnicianTrainingAcademyService:
    """
    Continuous Professional Development & NCVT Skill Upgrade Engine.
    Administers technical certification exams and awards badges.
    """

    TRAINING_CURRICULUM = {
        "MOD_HVAC_01": {
            "title": "Inverter AC IPM Diagnostics & IGBT Micro-Soldering",
            "category": "AIR_CONDITIONER",
            "duration_hours": 8,
            "passing_score_pct": 80,
            "badge": "Inverter Electronics Master"
        },
        "MOD_HVAC_02": {
            "title": "A2L Flammable Refrigerant R32 Safe Brazing Protocols",
            "category": "AIR_CONDITIONER",
            "duration_hours": 6,
            "passing_score_pct": 85,
            "badge": "Certified R32 Gas Specialist"
        },
        "MOD_WM_01": {
            "title": "Direct Drive Front Load Washer Bearing & Spider Overhaul",
            "category": "WASHING_MACHINE",
            "duration_hours": 10,
            "passing_score_pct": 75,
            "badge": "Heavy Mechanical Overhaul Specialist"
        },
        "MOD_RO_01": {
            "title": "Krishna River High TDS Membrane Descaling & Water Chemistry",
            "category": "RO_PURIFIER",
            "duration_hours": 5,
            "passing_score_pct": 80,
            "badge": "Water Purification Engineer"
        }
    }

    # Sample assessment quizzes
    ASSESSMENT_QUESTIONS = {
        "MOD_HVAC_02": [
            {
                "q_id": "Q1",
                "question": "What safety step is mandatory before brazing copper lines on an R32 air conditioner?",
                "options": ["Vent gas into room", "Nitrogen sweep and vacuum to 500 microns", "Spray water", "Use matches"],
                "correct_index": 1
            },
            {
                "q_id": "Q2",
                "question": "What is the ASHRAE flammability safety group classification of R-32 refrigerant?",
                "options": ["A1 (Non-flammable)", "A2L (Mildly Flammable)", "A3 (Higher Flammability)", "B2"],
                "correct_index": 1
            }
        ]
    }

    def __init__(self):
        self.technician_certifications: Dict[int, List[Dict[str, Any]]] = {}

    def submit_module_assessment(
        self,
        technician_id: int,
        module_code: str,
        user_answers: Dict[str, int]
    ) -> Dict[str, Any]:
        """
        Evaluates technician quiz answers, calculates percentage score,
        and issues digital certificate if score >= passing threshold.
        """
        mod_info = self.TRAINING_CURRICULUM.get(module_code.upper())
        if not mod_info:
            return {"success": False, "error": f"Unknown module code '{module_code}'"}

        questions = self.ASSESSMENT_QUESTIONS.get(module_code.upper(), [])
        if not questions:
            # Default passing score for standard practical demonstration
            score = 90.0
            passed = True
        else:
            correct_count = 0
            for q in questions:
                qid = q["q_id"]
                if user_answers.get(qid) == q["correct_index"]:
                    correct_count += 1
            score = round((correct_count / len(questions)) * 100.0, 1)
            passed = score >= mod_info["passing_score_pct"]

        cert_record = {
            "module_code": module_code.upper(),
            "module_title": mod_info["title"],
            "score_achieved_pct": score,
            "passed": passed,
            "badge_awarded": mod_info["badge"] if passed else None,
            "assessed_at": datetime.now().isoformat(),
            "certificate_id": f"CERT-VJA-{module_code}-{technician_id}" if passed else None
        }

        if technician_id not in self.technician_certifications:
            self.technician_certifications[technician_id] = []

        if passed:
            self.technician_certifications[technician_id].append(cert_record)

        return {
            "success": True,
            "technician_id": technician_id,
            "assessment": cert_record
        }

    def get_technician_badges(self, technician_id: int) -> List[str]:
        """Returns all verified training badges awarded to technician."""
        certs = self.technician_certifications.get(technician_id, [])
        return [c["badge_awarded"] for c in certs if c.get("badge_awarded")]


# Global singleton instance
technician_training_service = TechnicianTrainingAcademyService()
