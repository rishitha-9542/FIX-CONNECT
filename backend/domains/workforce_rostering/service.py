"""
FIXCONNECT - Workforce Rostering, Leave & Shift Swap Service
"""

from datetime import date, datetime, timezone
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import or_

from backend.extensions import db
from backend.models import User
from backend.domains.workforce_rostering.models import (
    LeaveCompOffRequest,
    ShiftSwapRequest,
    TechnicianShiftAssignment,
)
from backend.domains.workforce_rostering.rostering_engine import (
    TIME_OFF_LEAVE_TYPES,
    calculate_comp_off_summary,
    calculate_overtime_multiplier,
    check_technician_assignment_conflicts,
    compute_zone_coverage,
    get_holiday_metadata,
)
from backend.domains.workforce_rostering.validators import (
    WorkforceRosteringError,
    parse_iso_date,
    validate_decision,
    validate_leave_payload,
    validate_shift_payload,
    validate_swap_offer_payload,
)
from backend.services.technician_roster_service import TechnicianRosterService


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class WorkforceRosteringService:
    """Persisted workforce shift scheduling, AP holiday multipliers, leave/comp-off, and shift swaps."""

    @staticmethod
    def _require_active_technician(user_id: int) -> User:
        user = db.session.get(User, user_id)
        if not user:
            raise WorkforceRosteringError(f"Technician user #{user_id} not found", status_code=404)
        if (user.role or '').upper() != 'TECHNICIAN' or (user.status or '').upper() != 'ACTIVE':
            raise WorkforceRosteringError(f"User #{user_id} is not an active technician", status_code=400)
        return user

    @staticmethod
    def list_ap_holidays() -> List[Dict[str, str]]:
        return [
            {'date': d, 'name': name}
            for d, name in sorted(TechnicianRosterService.AP_HOLIDAYS_2026.items())
        ]

    @staticmethod
    def list_active_technicians() -> List[Dict[str, Any]]:
        users = (
            User.query.filter_by(role='TECHNICIAN', status='ACTIVE')
            .order_by(User.id.asc())
            .all()
        )
        rows = []
        for u in users:
            prof = u.technician_profile
            rows.append({
                'id': u.id,
                'name': prof.name if prof else u.email,
                'base_area': prof.base_area if prof else 'Vijayawada',
                'specialty': prof.specialty if prof else 'Field Specialist',
            })
        return rows

    @staticmethod
    def create_shift_assignment(payload: Dict[str, Any]) -> Dict[str, Any]:
        clean = validate_shift_payload(payload)
        tech = WorkforceRosteringService._require_active_technician(clean['technician_id'])

        existing_shifts = TechnicianShiftAssignment.query.filter_by(
            technician_id=tech.id,
            shift_date=clean['shift_date'],
        ).all()
        approved_leaves = LeaveCompOffRequest.query.filter_by(
            technician_id=tech.id,
            status='APPROVED',
        ).all()

        conflict = check_technician_assignment_conflicts(
            existing_shifts,
            approved_leaves,
            clean['shift_date'],
            clean['slot'],
        )
        if conflict:
            raise WorkforceRosteringError(conflict, status_code=409)

        comp = calculate_overtime_multiplier(clean['shift_date'], clean['slot'])
        shift = TechnicianShiftAssignment(
            shift_ref=_gen_ref('SFT'),
            technician_id=tech.id,
            shift_date=clean['shift_date'],
            slot=clean['slot'],
            zone_code=clean['zone_code'],
            is_holiday_shift=comp['is_holiday_shift'],
            overtime_multiplier=comp['overtime_multiplier'],
            status='SCHEDULED',
        )
        db.session.add(shift)
        db.session.commit()

        result = shift.to_dict()
        result['holiday_name'] = comp['holiday_name']
        result['comp_off_credit_days'] = comp['comp_off_credit_days']
        return result

    @staticmethod
    def list_shifts(
        *,
        technician_id: Optional[int] = None,
        shift_date: Optional[str] = None,
        zone_code: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = TechnicianShiftAssignment.query
        if technician_id is not None:
            query = query.filter_by(technician_id=technician_id)
        if shift_date:
            parsed = parse_iso_date(shift_date, 'shift_date')
            query = query.filter_by(shift_date=parsed)
        if zone_code:
            query = query.filter_by(zone_code=zone_code.strip())
        if status:
            query = query.filter_by(status=status.strip().upper())

        rows = query.order_by(
            TechnicianShiftAssignment.shift_date.asc(),
            TechnicianShiftAssignment.id.asc(),
        ).all()
        enriched = []
        for s in rows:
            item = s.to_dict()
            meta = get_holiday_metadata(s.shift_date)
            item['holiday_name'] = meta['holiday_name']
            enriched.append(item)
        return enriched

    @staticmethod
    def check_in_shift(shift_id: int, *, actor_user_id: int, actor_role: str) -> Dict[str, Any]:
        shift = db.session.get(TechnicianShiftAssignment, shift_id)
        if not shift:
            raise WorkforceRosteringError("Shift assignment not found", status_code=404)
        if actor_role.upper() != 'ADMIN' and shift.technician_id != actor_user_id:
            raise WorkforceRosteringError("Forbidden: cannot check in for another technician's shift", status_code=403)
        if shift.status != 'SCHEDULED':
            raise WorkforceRosteringError(
                f"Cannot check in when shift status is '{shift.status}'",
                status_code=409,
            )
        shift.status = 'CHECKED_IN'
        shift.checked_in_at = _utcnow()
        db.session.commit()
        return shift.to_dict()

    @staticmethod
    def complete_shift(shift_id: int, *, actor_user_id: int, actor_role: str) -> Dict[str, Any]:
        shift = db.session.get(TechnicianShiftAssignment, shift_id)
        if not shift:
            raise WorkforceRosteringError("Shift assignment not found", status_code=404)
        if actor_role.upper() != 'ADMIN' and shift.technician_id != actor_user_id:
            raise WorkforceRosteringError("Forbidden: cannot complete another technician's shift", status_code=403)
        if shift.status != 'CHECKED_IN':
            raise WorkforceRosteringError(
                f"Shift must be CHECKED_IN before completion (current: '{shift.status}')",
                status_code=409,
            )
        shift.status = 'COMPLETED'
        db.session.commit()
        return shift.to_dict()

    @staticmethod
    def cancel_shift(shift_id: int) -> Dict[str, Any]:
        shift = db.session.get(TechnicianShiftAssignment, shift_id)
        if not shift:
            raise WorkforceRosteringError("Shift assignment not found", status_code=404)
        if shift.status in ('COMPLETED', 'CANCELLED'):
            raise WorkforceRosteringError(
                f"Cannot cancel shift in '{shift.status}' status",
                status_code=409,
            )
        shift.status = 'CANCELLED'
        now = _utcnow()
        open_swaps = ShiftSwapRequest.query.filter(
            ShiftSwapRequest.shift_id == shift.id,
            ShiftSwapRequest.status.in_(['PENDING_PEER', 'PENDING_ADMIN']),
        ).all()
        for swap in open_swaps:
            swap.status = 'REJECTED'
            swap.resolved_at = now
        db.session.commit()
        return shift.to_dict()

    @staticmethod
    def submit_leave_request(payload: Dict[str, Any], *, technician_id: int) -> Dict[str, Any]:
        clean = validate_leave_payload(payload)
        WorkforceRosteringService._require_active_technician(technician_id)

        existing = LeaveCompOffRequest.query.filter_by(technician_id=technician_id).all()

        if clean['request_type'] in TIME_OFF_LEAVE_TYPES:
            for req in existing:
                if (
                    req.request_type in TIME_OFF_LEAVE_TYPES
                    and req.status in ('PENDING', 'APPROVED')
                    and req.start_date <= clean['end_date']
                    and req.end_date >= clean['start_date']
                ):
                    raise WorkforceRosteringError(
                        f"Overlapping {req.request_type} request ({req.request_ref}) already exists for these dates",
                        status_code=409,
                    )

        if clean['request_type'] == 'COMP_OFF_REDEEM':
            summary = calculate_comp_off_summary(existing)
            if clean['hours_or_days'] > summary['available_comp_off']:
                raise WorkforceRosteringError(
                    f"Insufficient comp-off balance: requested {clean['hours_or_days']}, available {summary['available_comp_off']}",
                    status_code=409,
                )

        leave_req = LeaveCompOffRequest(
            request_ref=_gen_ref('LVR'),
            technician_id=technician_id,
            request_type=clean['request_type'],
            start_date=clean['start_date'],
            end_date=clean['end_date'],
            hours_or_days=clean['hours_or_days'],
            reason=clean['reason'],
            status='PENDING',
        )
        db.session.add(leave_req)
        db.session.commit()
        return leave_req.to_dict()

    @staticmethod
    def list_leave_requests(
        *,
        technician_id: Optional[int] = None,
        status: Optional[str] = None,
        request_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = LeaveCompOffRequest.query
        if technician_id is not None:
            query = query.filter_by(technician_id=technician_id)
        if status:
            query = query.filter_by(status=status.strip().upper())
        if request_type:
            query = query.filter_by(request_type=request_type.strip().upper())

        rows = query.order_by(
            LeaveCompOffRequest.created_at.desc(),
            LeaveCompOffRequest.id.desc(),
        ).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_leave_balance(technician_id: int) -> Dict[str, Any]:
        WorkforceRosteringService._require_active_technician(technician_id)
        rows = LeaveCompOffRequest.query.filter_by(technician_id=technician_id).all()
        return {
            'technician_id': technician_id,
            **calculate_comp_off_summary(rows),
        }

    @staticmethod
    def review_leave_request(
        request_id: int,
        payload: Dict[str, Any],
        *,
        admin_user_id: int,
    ) -> Dict[str, Any]:
        decision = validate_decision(payload.get('decision'), ('APPROVE', 'REJECT'))
        leave_req = db.session.get(LeaveCompOffRequest, request_id)
        if not leave_req:
            raise WorkforceRosteringError("Leave/comp-off request not found", status_code=404)
        if leave_req.status != 'PENDING':
            raise WorkforceRosteringError(
                f"Leave request already reviewed ({leave_req.status})",
                status_code=409,
            )

        cancelled_shift_refs: List[str] = []
        now = _utcnow()

        if decision == 'APPROVE':
            if leave_req.request_type == 'COMP_OFF_REDEEM':
                other_rows = LeaveCompOffRequest.query.filter(
                    LeaveCompOffRequest.technician_id == leave_req.technician_id,
                    LeaveCompOffRequest.id != leave_req.id,
                ).all()
                summary = calculate_comp_off_summary(other_rows)
                if leave_req.hours_or_days > summary['available_comp_off']:
                    raise WorkforceRosteringError(
                        f"Insufficient approved comp-off balance ({summary['available_comp_off']} available)",
                        status_code=409,
                    )

            if leave_req.request_type in TIME_OFF_LEAVE_TYPES:
                conflicting_shifts = TechnicianShiftAssignment.query.filter(
                    TechnicianShiftAssignment.technician_id == leave_req.technician_id,
                    TechnicianShiftAssignment.shift_date >= leave_req.start_date,
                    TechnicianShiftAssignment.shift_date <= leave_req.end_date,
                    TechnicianShiftAssignment.status.in_(['SCHEDULED', 'SWAP_PENDING']),
                ).all()
                for shift in conflicting_shifts:
                    shift.status = 'CANCELLED'
                    cancelled_shift_refs.append(shift.shift_ref)
                    open_swaps = ShiftSwapRequest.query.filter(
                        ShiftSwapRequest.shift_id == shift.id,
                        ShiftSwapRequest.status.in_(['PENDING_PEER', 'PENDING_ADMIN']),
                    ).all()
                    for swap in open_swaps:
                        swap.status = 'REJECTED'
                        swap.resolved_at = now

            leave_req.status = 'APPROVED'
        else:
            leave_req.status = 'REJECTED'

        leave_req.reviewed_by_user_id = admin_user_id
        leave_req.reviewed_at = now
        db.session.commit()

        result = leave_req.to_dict()
        result['cancelled_shift_refs'] = cancelled_shift_refs
        return result

    @staticmethod
    def create_swap_offer(
        payload: Dict[str, Any],
        *,
        actor_user_id: int,
        actor_role: str,
    ) -> Dict[str, Any]:
        clean = validate_swap_offer_payload(payload)
        shift = db.session.get(TechnicianShiftAssignment, clean['shift_id'])
        if not shift:
            raise WorkforceRosteringError("Shift assignment not found", status_code=404)

        if actor_role.upper() != 'ADMIN' and shift.technician_id != actor_user_id:
            raise WorkforceRosteringError("Forbidden: you can only request swaps for your own shifts", status_code=403)

        if shift.status != 'SCHEDULED':
            raise WorkforceRosteringError(
                f"Only SCHEDULED shifts can be swapped (current status: '{shift.status}')",
                status_code=409,
            )

        if clean['target_tech_id'] == shift.technician_id:
            raise WorkforceRosteringError("Cannot swap a shift with the same technician", status_code=400)

        target_tech = WorkforceRosteringService._require_active_technician(clean['target_tech_id'])

        existing_open = ShiftSwapRequest.query.filter(
            ShiftSwapRequest.shift_id == shift.id,
            ShiftSwapRequest.status.in_(['PENDING_PEER', 'PENDING_ADMIN']),
        ).first()
        if existing_open:
            raise WorkforceRosteringError("An open swap request already exists for this shift", status_code=409)

        target_shifts = TechnicianShiftAssignment.query.filter_by(
            technician_id=target_tech.id,
            shift_date=shift.shift_date,
        ).all()
        target_leaves = LeaveCompOffRequest.query.filter_by(
            technician_id=target_tech.id,
            status='APPROVED',
        ).all()
        conflict = check_technician_assignment_conflicts(
            target_shifts,
            target_leaves,
            shift.shift_date,
            shift.slot,
        )
        if conflict:
            raise WorkforceRosteringError(f"Target technician unavailable: {conflict}", status_code=409)

        swap = ShiftSwapRequest(
            swap_ref=_gen_ref('SWP'),
            shift_id=shift.id,
            requesting_tech_id=shift.technician_id,
            target_tech_id=target_tech.id,
            reason=clean['reason'],
            status='PENDING_PEER',
        )
        shift.status = 'SWAP_PENDING'
        db.session.add(swap)
        db.session.commit()
        return swap.to_dict()

    @staticmethod
    def peer_respond_swap(
        swap_id: int,
        payload: Dict[str, Any],
        *,
        actor_user_id: int,
    ) -> Dict[str, Any]:
        decision = validate_decision(payload.get('decision'), ('ACCEPT', 'DECLINE'))
        swap = db.session.get(ShiftSwapRequest, swap_id)
        if not swap:
            raise WorkforceRosteringError("Shift swap request not found", status_code=404)

        if swap.target_tech_id != actor_user_id:
            raise WorkforceRosteringError(
                "Forbidden: only the target peer technician can accept or decline this swap offer",
                status_code=403,
            )

        if swap.status != 'PENDING_PEER':
            raise WorkforceRosteringError(
                f"Swap request is not awaiting peer confirmation (status: '{swap.status}')",
                status_code=409,
            )

        shift = swap.shift
        if decision == 'ACCEPT':
            if not shift or shift.status != 'SWAP_PENDING':
                raise WorkforceRosteringError("Underlying shift is no longer available for swap", status_code=409)
            target_shifts = TechnicianShiftAssignment.query.filter_by(
                technician_id=swap.target_tech_id,
                shift_date=shift.shift_date,
            ).all()
            target_leaves = LeaveCompOffRequest.query.filter_by(
                technician_id=swap.target_tech_id,
                status='APPROVED',
            ).all()
            conflict = check_technician_assignment_conflicts(
                target_shifts,
                target_leaves,
                shift.shift_date,
                shift.slot,
            )
            if conflict:
                raise WorkforceRosteringError(f"Conflict prevents accepting swap: {conflict}", status_code=409)
            swap.status = 'PENDING_ADMIN'
        else:
            swap.status = 'REJECTED'
            swap.resolved_at = _utcnow()
            if shift and shift.status == 'SWAP_PENDING':
                shift.status = 'SCHEDULED'

        db.session.commit()
        return swap.to_dict()

    @staticmethod
    def admin_review_swap(swap_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        decision = validate_decision(payload.get('decision'), ('APPROVE', 'REJECT'))
        swap = db.session.get(ShiftSwapRequest, swap_id)
        if not swap:
            raise WorkforceRosteringError("Shift swap request not found", status_code=404)

        shift = swap.shift
        now = _utcnow()

        if decision == 'APPROVE':
            if swap.status != 'PENDING_ADMIN':
                raise WorkforceRosteringError(
                    f"Swap request must be in PENDING_ADMIN before approval (current: '{swap.status}')",
                    status_code=409,
                )
            if not shift or shift.status != 'SWAP_PENDING':
                raise WorkforceRosteringError("Underlying shift is no longer in SWAP_PENDING state", status_code=409)

            target_shifts = TechnicianShiftAssignment.query.filter_by(
                technician_id=swap.target_tech_id,
                shift_date=shift.shift_date,
            ).all()
            target_leaves = LeaveCompOffRequest.query.filter_by(
                technician_id=swap.target_tech_id,
                status='APPROVED',
            ).all()
            conflict = check_technician_assignment_conflicts(
                target_shifts,
                target_leaves,
                shift.shift_date,
                shift.slot,
            )
            if conflict:
                raise WorkforceRosteringError(f"Target technician conflict on approval: {conflict}", status_code=409)

            shift.technician_id = swap.target_tech_id
            shift.status = 'SCHEDULED'
            swap.status = 'APPROVED'
            swap.resolved_at = now
        else:
            if swap.status not in ('PENDING_PEER', 'PENDING_ADMIN'):
                raise WorkforceRosteringError(
                    f"Swap request already resolved ({swap.status})",
                    status_code=409,
                )
            swap.status = 'REJECTED'
            swap.resolved_at = now
            if shift and shift.status == 'SWAP_PENDING':
                shift.status = 'SCHEDULED'

        db.session.commit()
        return swap.to_dict()

    @staticmethod
    def list_swaps(
        *,
        actor_user_id: Optional[int] = None,
        actor_role: str = 'ADMIN',
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = ShiftSwapRequest.query
        if actor_role.upper() != 'ADMIN' and actor_user_id is not None:
            query = query.filter(
                or_(
                    ShiftSwapRequest.requesting_tech_id == actor_user_id,
                    ShiftSwapRequest.target_tech_id == actor_user_id,
                )
            )
        if status:
            query = query.filter_by(status=status.strip().upper())

        rows = query.order_by(
            ShiftSwapRequest.created_at.desc(),
            ShiftSwapRequest.id.desc(),
        ).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_zone_coverage_report(target_date_str: Optional[str] = None) -> Dict[str, Any]:
        target_date = parse_iso_date(target_date_str, 'date') if target_date_str else date.today()
        shifts = TechnicianShiftAssignment.query.filter_by(shift_date=target_date).all()
        return compute_zone_coverage(shifts, target_date)
