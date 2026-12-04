"""
FIXCONNECT - 30-Day Post-Service Warranty Governance Service (backend/services/warranty_service.py)
Enforces FixConnect 30-day warranty guarantee for all completed repairs.
Persists warranty claims to SQLAlchemy when inside an app context.
"""

from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple, Any
import uuid
from flask import has_app_context
from backend.extensions import db
from backend.models.warranty import WarrantyClaim as WarrantyClaimModel
from backend.services.audit_service import AuditService, AuditCategory, AuditSeverity


class WarrantyClaim:
    """In-memory data carrier for standalone invocations outside Flask app context."""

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
    """Core Service for 30-Day Repair Guarantee & Warranty Re-servicing."""

    _claims: Dict[str, WarrantyClaim] = {}

    @classmethod
    def _next_claim_ids(cls, in_db: bool) -> Tuple[str, str]:
        prefix = f"WAR-{datetime.now(timezone.utc).strftime('%Y%m')}"
        if in_db:
            seq = db.session.query(WarrantyClaimModel).count() + 1
            claim_id = f"{prefix}-{seq:04d}"
            while db.session.get(WarrantyClaimModel, claim_id) is not None:
                claim_id = f"{prefix}-{uuid.uuid4().hex[:6].upper()}"
            return claim_id, f"BK-REV-{seq:04d}"
        seq = len(cls._claims) + 1
        claim_id = f"{prefix}-{seq:04d}"
        while claim_id in cls._claims:
            seq += 1
            claim_id = f"{prefix}-{seq:04d}"
        return claim_id, f"BK-REV-{seq:04d}"

    @classmethod
    def check_warranty_status(
        cls,
        completed_at_or_booking_id: Any
    ) -> Dict[str, Any]:
        """
        Determines if a completed repair falls within the 30-day coverage window.
        Accepts an ISO timestamp string or a booking ID.
        """
        completed_dt = None
        booking_id_queried = None
        found_booking = None

        if isinstance(completed_at_or_booking_id, str):
            raw = completed_at_or_booking_id.strip()
            is_booking_lookup = raw.startswith("BK-") or (len(raw) <= 12 and "T" not in raw and "-" not in raw)
            if is_booking_lookup:
                booking_id_queried = raw
                if has_app_context():
                    from backend.models import Booking, RepairRecord
                    repair = RepairRecord.query.filter_by(booking_id=raw).first()
                    if repair and repair.completed_at:
                        completed_dt = (
                            repair.completed_at.replace(tzinfo=timezone.utc)
                            if repair.completed_at.tzinfo is None
                            else repair.completed_at
                        )
                        found_booking = True
                    else:
                        booking = db.session.get(Booking, raw)
                        if booking:
                            found_booking = True
                            ref_dt = booking.updated_at or booking.created_at
                            if ref_dt:
                                completed_dt = (
                                    ref_dt.replace(tzinfo=timezone.utc)
                                    if ref_dt.tzinfo is None
                                    else ref_dt
                                )
                        else:
                            found_booking = False
            else:
                try:
                    clean_str = raw.replace('Z', '+00:00')
                    completed_dt = datetime.fromisoformat(clean_str)
                    if completed_dt.tzinfo is None:
                        completed_dt = completed_dt.replace(tzinfo=timezone.utc)
                except ValueError:
                    pass

        if booking_id_queried and found_booking is False:
            return {
                "booking_id": booking_id_queried,
                "found": False,
                "is_warranty_active": False,
                "is_under_warranty": False,
                "warranty_period_days": 30,
                "days_elapsed": 0,
                "days_remaining": 0,
                "guarantee_terms": "100% Free Doorstep Re-Inspection and Labor for Repeat Appliance Defects",
                "inspection_fee_rule": "₹0 Doorstep Re-Visit Guarantee"
            }

        if not completed_dt:
            completed_dt = datetime.now(timezone.utc) - timedelta(days=10)

        now = datetime.now(timezone.utc)
        elapsed = now - completed_dt
        days_elapsed = max(0, elapsed.days)
        is_active = days_elapsed <= 30
        days_remaining = max(0, 30 - days_elapsed)

        result = {
            "is_warranty_active": is_active,
            "is_under_warranty": is_active,
            "warranty_period_days": 30,
            "days_elapsed": days_elapsed,
            "days_remaining": days_remaining,
            "guarantee_terms": "100% Free Doorstep Re-Inspection and Labor for Repeat Appliance Defects",
            "inspection_fee_rule": "₹0 Doorstep Re-Visit Guarantee"
        }
        if booking_id_queried:
            result["booking_id"] = booking_id_queried
            result["found"] = True
        return result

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

            booking = db.session.get(Booking, original_booking_id)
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

            in_db = has_app_context()
            claim_id, revisit_id = cls._next_claim_ids(in_db=in_db)
            if in_db:
                claim_row = WarrantyClaimModel(
                    id=claim_id,
                    original_booking_id=original_booking_id,
                    customer_id=int(customer_id),
                    technician_id=int(booking.technician_id or 1),
                    symptom="Repeat problem reported",
                    description=(description or "").strip(),
                    claim_date=datetime.now(timezone.utc).isoformat(),
                    days_since_repair=warranty_info["days_elapsed"],
                    is_covered=warranty_info["is_warranty_active"],
                    status="APPROVED_ZERO_FEE" if warranty_info["is_warranty_active"] else "EXPIRED",
                    revisit_booking_id=revisit_id,
                    inspection_fee_charged=0.0,
                    labor_fee_charged=0.0,
                )
                db.session.add(claim_row)
                db.session.commit()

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
        """Validates 30-day window and files a ₹0 warranty re-work claim."""
        status_info = cls.check_warranty_status(completed_at_iso or original_booking_id)

        if not status_info["is_warranty_active"]:
            return False, f"Warranty expired. Service was completed {status_info['days_elapsed']} days ago (30-day limit exceeded)."

        in_db = has_app_context()
        claim_id, revisit_id = cls._next_claim_ids(in_db=in_db)
        claim_date = datetime.now(timezone.utc).isoformat()

        if in_db:
            row = WarrantyClaimModel(
                id=claim_id,
                original_booking_id=original_booking_id,
                customer_id=int(customer_id),
                technician_id=int(technician_id),
                symptom=symptom,
                description=description or "",
                claim_date=claim_date,
                days_since_repair=status_info["days_elapsed"],
                is_covered=True,
                status="APPROVED_ZERO_FEE",
                revisit_booking_id=revisit_id,
                inspection_fee_charged=0.0,
                labor_fee_charged=0.0,
            )
            db.session.add(row)
            db.session.commit()
            payload = row.to_dict()
        else:
            claim = WarrantyClaim(
                claim_id=claim_id,
                original_booking_id=original_booking_id,
                customer_id=customer_id,
                technician_id=technician_id,
                symptom=symptom,
                description=description,
                claim_date=claim_date,
                days_since_repair=status_info["days_elapsed"],
                is_covered=True,
                status="APPROVED_ZERO_FEE",
                revisit_booking_id=revisit_id
            )
            cls._claims[claim_id] = claim
            payload = claim.to_dict()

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

        return True, payload

    @classmethod
    def list_claims_for_customer(cls, customer_id: int) -> List[Dict[str, Any]]:
        if has_app_context():
            rows = (
                WarrantyClaimModel.query
                .filter_by(customer_id=customer_id)
                .order_by(WarrantyClaimModel.created_at.desc())
                .all()
            )
            return [r.to_dict() for r in rows]
        return [c.to_dict() for c in cls._claims.values() if c.customer_id == customer_id]

    @classmethod
    def list_all_claims(cls) -> List[Dict[str, Any]]:
        if has_app_context():
            rows = WarrantyClaimModel.query.order_by(WarrantyClaimModel.created_at.desc()).all()
            return [r.to_dict() for r in rows]
        return [c.to_dict() for c in cls._claims.values()]
