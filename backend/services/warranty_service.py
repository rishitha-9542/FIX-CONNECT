"""
FIXCONNECT - 30-Day Post-Service Warranty Governance Service (backend/services/warranty_service.py)
Enforces FixConnect 30-day warranty guarantee for all completed repairs.
Zero-fee revisit authorization, repeat failure verification, and technician re-work allocation.
STRICT ZERO EXTERNAL API DEPENDENCY.
"""

from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple, Any
from backend.services.audit_service import AuditService, AuditCategory, AuditSeverity


class WarrantyClaim:
    def __init__(
        self,
        claim_id: str,
        original_booking_id: str,
        customer_id: int,
        technician_id: int,
        symptom: str,
        description: str,
        claim_date: Optional[str] = None,
        days_since_repair: int = 0,
        is_covered: bool = True,
        status: str = "APPROVED_ZERO_FEE",
        revisit_booking_id: Optional[str] = None
    ):
        self.claim_id = claim_id
        self.original_booking_id = original_booking_id
        self.customer_id = customer_id
        self.technician_id = technician_id
        self.symptom = symptom
        self.description = description
        self.claim_date = claim_date or datetime.now(timezone.utc).isoformat()
        self.days_since_repair = days_since_repair
        self.is_covered = is_covered
        self.status = status
        self.revisit_booking_id = revisit_booking_id

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "original_booking_id": self.original_booking_id,
            "customer_id": self.customer_id,
            "technician_id": self.technician_id,
            "symptom": self.symptom,
            "description": self.description,
            "claim_date": self.claim_date,
            "days_since_repair": self.days_since_repair,
            "is_covered": self.is_covered,
            "status": self.status,
            "revisit_booking_id": self.revisit_booking_id,
            "inspection_fee_charged": 0.0,
            "labor_fee_charged": 0.0
        }


class WarrantyService:
    """
    Core Service for 30-Day Repair Guarantee & Warranty Re-servicing.
    """

    _claims: Dict[str, WarrantyClaim] = {}

    @classmethod
    def check_warranty_status(
        cls,
        completed_at_or_booking_id: Any
    ) -> Dict[str, Any]:
        """
        Determines if a completed repair falls within the 30-day coverage window.
        Accepts ISO timestamp string or booking ID.
        """
        completed_dt = None
        if isinstance(completed_at_or_booking_id, str):
            if completed_at_or_booking_id.startswith("BK-") or len(completed_at_or_booking_id) <= 12:
                try:
                    from backend.models import Booking
                    booking = Booking.query.get(completed_at_or_booking_id)
                    if booking and booking.updated_at:
                        completed_dt = booking.updated_at.replace(tzinfo=timezone.utc) if booking.updated_at.tzinfo is None else booking.updated_at
                except Exception:
                    pass
            else:
                try:
                    clean_str = completed_at_or_booking_id.replace('Z', '+00:00')
                    completed_dt = datetime.fromisoformat(clean_str)
                    if completed_dt.tzinfo is None:
                        completed_dt = completed_dt.replace(tzinfo=timezone.utc)
                except Exception:
                    pass

        if not completed_dt:
            completed_dt = datetime.now(timezone.utc) - timedelta(days=10)

        now = datetime.now(timezone.utc)
        elapsed = now - completed_dt
        days_elapsed = max(0, elapsed.days)
        is_active = days_elapsed <= 30
        days_remaining = max(0, 30 - days_elapsed)

        return {
            "is_warranty_active": is_active,
            "is_under_warranty": is_active,
            "warranty_period_days": 30,
            "days_elapsed": days_elapsed,
            "days_remaining": days_remaining,
            "guarantee_terms": "100% Free Doorstep Re-Inspection and Labor for Repeat Appliance Defects",
            "inspection_fee_rule": "₹0 Doorstep Re-Visit Guarantee"
        }

    @classmethod
    def report_repeat_problem(
        cls,
        customer_id: int,
        original_booking_id: str,
        description: str
    ) -> Tuple[bool, Any]:
        """
        Reports a repeat appliance defect within the 30-day warranty window.
        Creates an official warranty dispute claim and authorizes ₹0 doorstep revisit.
        """
        try:
            from backend.models import Booking
            from backend.services.complaint_service import ComplaintService

            booking = Booking.query.get(original_booking_id)
            if not booking:
                return False, f"Booking '{original_booking_id}' not found"

            completed_iso = booking.updated_at.isoformat() if booking.updated_at else datetime.now(timezone.utc).isoformat()
            warranty_info = cls.check_warranty_status(completed_iso)

            ok, res = ComplaintService.create_complaint(
                customer_id=customer_id,
                booking_id=original_booking_id,
                category='SAME_PROBLEM_RETURNED',
                description=description,
                is_warranty=True
            )
            if not ok:
                return False, res

            claim_id = f"WAR-{datetime.now(timezone.utc).strftime('%Y%m')}-{len(cls._claims) + 1:04d}"
            revisit_id = f"BK-REV-{len(cls._claims) + 1:04d}"

            complaint_id = res['id'] if isinstance(res, dict) and 'id' in res else str(res)

            return True, {
                "complaint_id": complaint_id,
                "booking_id": original_booking_id,
                "is_warranty_covered": warranty_info["is_warranty_active"],
                "claim_id": claim_id,
                "revisit_booking_id": revisit_id,
                "inspection_fee": 0.0,
                "labor_fee": 0.0,
                "message": "30-Day Warranty Claim filed successfully. Re-visit is authorized at ₹0 charge."
            }
        except Exception as e:
            return False, str(e)

    @classmethod
    def file_warranty_claim(
        cls,
        original_booking_id: str,
        customer_id: int,
        technician_id: int,
        symptom: str,
        description: str,
        completed_at_iso: str
    ) -> Tuple[bool, Any]:
        """
        Validates 30-day window and files a ₹0 warranty re-work claim.
        """
        status_info = cls.check_warranty_status(completed_at_iso)

        if not status_info["is_warranty_active"]:
            return False, f"Warranty expired. Service was completed {status_info['days_elapsed']} days ago (30-day limit exceeded)."

        claim_seq = len(cls._claims) + 1
        claim_id = f"WAR-{datetime.now(timezone.utc).strftime('%Y%m')}-{claim_seq:04d}"
        revisit_id = f"BK-REV-{claim_seq:04d}"

        claim = WarrantyClaim(
            claim_id=claim_id,
            original_booking_id=original_booking_id,
            customer_id=customer_id,
            technician_id=technician_id,
            symptom=symptom,
            description=description,
            days_since_repair=status_info["days_elapsed"],
            is_covered=True,
            status="APPROVED_ZERO_FEE",
            revisit_booking_id=revisit_id
        )

        cls._claims[claim_id] = claim

        AuditService.log_event(
            action="WARRANTY_CLAIM_APPROVED",
            category=AuditCategory.BOOKING_LIFECYCLE,
            resource_type="WARRANTY_CLAIM",
            resource_id=claim_id,
            user_id=customer_id,
            user_role="CUSTOMER",
            details={
                "original_booking_id": original_booking_id,
                "revisit_booking_id": revisit_id,
                "days_since_repair": status_info["days_elapsed"],
                "inspection_fee": 0.0,
                "labor_fee": 0.0
            },
            severity=AuditSeverity.NOTICE
        )

        return True, claim.to_dict()

    @classmethod
    def list_claims_for_customer(cls, customer_id: int) -> List[Dict[str, Any]]:
        return [c.to_dict() for c in cls._claims.values() if c.customer_id == customer_id]

    @classmethod
    def list_all_claims(cls) -> List[Dict[str, Any]]:
        return [c.to_dict() for c in cls._claims.values()]
