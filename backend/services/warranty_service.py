"""
FIXCONNECT - 30-Day Post-Service Warranty Governance Service (backend/services/warranty_service.py)
Enforces FixConnect 30-day warranty guarantee for all completed repairs.
Persists warranty claims to SQLAlchemy when inside an app context.
"""

from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple, Any
import hashlib
import uuid
from flask import has_app_context
from backend.extensions import db
from backend.models.warranty import (
    WarrantyClaim as WarrantyClaimModel,
    WarrantyCertificate,
    WarrantyClaimEvent,
)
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
                db.session.add(WarrantyClaimEvent(
                    claim_id=claim_id,
                    event_type='FILED',
                    notes=f"Repeat problem reported under 30-day warranty: {(description or '').strip()}",
                    actor_user_id=None,
                ))
                cert = WarrantyCertificate.query.filter_by(booking_id=original_booking_id).first()
                if cert:
                    cert.claim_count = int(cert.claim_count or 0) + 1
                    cert.status = 'CLAIMED'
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
            db.session.add(WarrantyClaimEvent(
                claim_id=claim_id,
                event_type='FILED',
                notes=f"Zero-fee claim filed for symptom: {symptom}",
                actor_user_id=None,
            ))
            cert = WarrantyCertificate.query.filter_by(booking_id=original_booking_id).first()
            if cert:
                cert.claim_count = int(cert.claim_count or 0) + 1
                cert.status = 'CLAIMED'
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

    @classmethod
    def _build_certificate_hash(cls, cert_id: str, booking_id: str, customer_id: int, expires_at_iso: str) -> str:
        raw = f"{cert_id}:{booking_id}:{customer_id}:{expires_at_iso}:FIXCONNECT_WARRANTY_V1"
        return hashlib.sha256(raw.encode('utf-8')).hexdigest()

    @classmethod
    def issue_repair_certificate(
        cls,
        booking_id: str,
        work_summary: Optional[str] = None,
        parts_covered: Optional[str] = None,
        coverage_days: int = 30,
    ) -> Tuple[bool, Any]:
        """Creates or fetches a verifiable 30-day warranty certificate for a repair booking."""
        if not has_app_context():
            return False, "Application context required"

        from backend.models import Booking, RepairRecord
        existing = WarrantyCertificate.query.filter_by(booking_id=booking_id).first()
        if existing:
            return True, existing.to_dict()

        booking = db.session.get(Booking, booking_id)
        repair = RepairRecord.query.filter_by(booking_id=booking_id).first()
        if not booking and not repair:
            return False, f"Booking '{booking_id}' not found"

        customer_id = repair.customer_id if repair else booking.customer_id
        technician_id = repair.technician_id if repair else booking.technician_id
        device_category = (
            repair.device_category if repair else getattr(booking, 'device_category', 'Appliance')
        )
        completed_base = (
            repair.completed_at if (repair and repair.completed_at)
            else (getattr(booking, 'updated_at', None) or datetime.now(timezone.utc))
        )
        if completed_base.tzinfo is None:
            completed_base = completed_base.replace(tzinfo=timezone.utc)

        expires_at = completed_base + timedelta(days=int(coverage_days or 30))
        now = datetime.now(timezone.utc)
        cert_status = 'ACTIVE' if expires_at >= now else 'EXPIRED'
        cert_id = f"WARCERT-{now.strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"
        digest = cls._build_certificate_hash(cert_id, booking_id, int(customer_id), expires_at.isoformat())

        cert = WarrantyCertificate(
            id=cert_id,
            booking_id=booking_id,
            repair_record_id=repair.id if repair else None,
            customer_id=int(customer_id),
            technician_id=int(technician_id) if technician_id else None,
            device_category=device_category,
            work_summary=work_summary or (repair.problem_fixed if repair else getattr(booking, 'problem_description', '')),
            parts_covered=parts_covered or (repair.parts_replaced if repair and repair.parts_replaced else 'Service workmanship & OEM spare parts'),
            coverage_days=int(coverage_days or 30),
            status=cert_status,
            claim_count=0,
            certificate_hash=digest,
            issued_at=completed_base,
            expires_at=expires_at,
        )
        db.session.add(cert)
        db.session.commit()
        return True, cert.to_dict()

    @classmethod
    def verify_certificate(cls, certificate_id: str) -> Tuple[bool, Any]:
        """Verifies a certificate digest and active 30-day warranty state."""
        cert = db.session.get(WarrantyCertificate, certificate_id)
        if not cert:
            return False, f"Warranty certificate '{certificate_id}' not found"

        exp = cert.expires_at
        if exp and exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        expected_hash = cls._build_certificate_hash(
            cert.id, cert.booking_id, int(cert.customer_id), exp.isoformat() if exp else ''
        )
        payload = cert.to_dict()
        payload['hash_verified'] = (expected_hash == cert.certificate_hash)
        payload['is_warranty_active'] = (payload['status'] in ('ACTIVE', 'CLAIMED') and payload['days_remaining'] > 0)
        return True, payload

    @classmethod
    def advance_claim_workflow(
        cls,
        claim_id: str,
        new_status: str,
        notes: str,
        actor_user_id: Optional[int] = None,
    ) -> Tuple[bool, Any]:
        """Transitions warranty claim lifecycle and records a persistent WarrantyClaimEvent."""
        claim = db.session.get(WarrantyClaimModel, claim_id)
        if not claim:
            return False, f"Warranty claim '{claim_id}' not found"

        normalized = (new_status or '').strip().upper()
        allowed_statuses = {
            'APPROVED_ZERO_FEE',
            'INSPECTOR_ASSIGNED',
            'REVISIT_SCHEDULED',
            'RESOLVED_FREE',
            'REJECTED',
            'EXPIRED',
        }
        if normalized not in allowed_statuses:
            return False, f"Invalid warranty claim status '{new_status}'"

        claim.status = normalized
        event = WarrantyClaimEvent(
            claim_id=claim.id,
            event_type=normalized,
            notes=(notes or f"Claim transitioned to {normalized}").strip(),
            actor_user_id=actor_user_id,
        )
        db.session.add(event)
        db.session.commit()

        events = [
            ev.to_dict()
            for ev in WarrantyClaimEvent.query
            .filter_by(claim_id=claim.id)
            .order_by(WarrantyClaimEvent.created_at.asc())
            .all()
        ]
        result = claim.to_dict()
        result['events'] = events
        return True, result

    @classmethod
    def get_repair_history_portfolio(cls, customer_id: int, user_id: Optional[int] = None) -> Dict[str, Any]:
        """Builds unified repair history + active 30-day warranty certificates + claims for customer UI."""
        from backend.models import Booking, RepairRecord

        repairs = (
            RepairRecord.query
            .filter_by(customer_id=customer_id)
            .order_by(RepairRecord.completed_at.desc())
            .all()
        )
        completed_bookings = (
            Booking.query
            .filter_by(customer_id=customer_id, status='COMPLETED')
            .order_by(Booking.updated_at.desc())
            .all()
        )

        certs_by_booking = {
            c.booking_id: c.to_dict()
            for c in WarrantyCertificate.query.filter_by(customer_id=customer_id).all()
        }

        items = []
        seen_bookings = set()
        for r in repairs:
            seen_bookings.add(r.booking_id)
            w_status = cls.check_warranty_status(r.booking_id)
            item = r.to_dict()
            item['warranty_status'] = w_status
            item['certificate'] = certs_by_booking.get(r.booking_id)
            items.append(item)

        for b in completed_bookings:
            if b.id in seen_bookings:
                continue
            seen_bookings.add(b.id)
            w_status = cls.check_warranty_status(b.id)
            items.append({
                'id': None,
                'booking_id': b.id,
                'customer_id': b.customer_id,
                'technician_id': b.technician_id,
                'technician_name': b.technician.name if getattr(b, 'technician', None) else None,
                'device_category': b.device_category,
                'device_model': b.device_model,
                'problem_fixed': b.problem_description,
                'parts_replaced': 'Standard service consumables',
                'total_amount': float(b.estimate.total_amount) if getattr(b, 'estimate', None) and b.estimate.total_amount is not None else 0.0,
                'completed_at': b.updated_at.isoformat() if b.updated_at else None,
                'warranty_valid_until': (b.updated_at + timedelta(days=30)).date().isoformat() if b.updated_at else None,
                'is_repeat_reported': False,
                'warranty_status': w_status,
                'certificate': certs_by_booking.get(b.id),
            })

        # Match claims recorded under either Customer.id or User.id for backwards compatibility
        candidate_ids = {int(customer_id)}
        if user_id is not None:
            candidate_ids.add(int(user_id))
        claim_rows = (
            WarrantyClaimModel.query
            .filter(WarrantyClaimModel.customer_id.in_(list(candidate_ids)))
            .order_by(WarrantyClaimModel.created_at.desc())
            .all()
        )
        claims_out = []
        for c in claim_rows:
            d = c.to_dict()
            d['events'] = [
                ev.to_dict()
                for ev in WarrantyClaimEvent.query
                .filter_by(claim_id=c.id)
                .order_by(WarrantyClaimEvent.created_at.asc())
                .all()
            ]
            claims_out.append(d)

        active_warranties = sum(
            1 for it in items if it.get('warranty_status', {}).get('is_warranty_active')
        )
        return {
            'summary': {
                'total_repairs': len(items),
                'active_warranties': active_warranties,
                'total_claims': len(claims_out),
                'issued_certificates': len(certs_by_booking),
            },
            'repairs': items,
            'claims': claims_out,
        }
