"""
FIXCONNECT - Branch Operations Service Layer
Handles ServiceBranch onboarding & lifecycle transitions, technician allocation,
capacity management, franchise royalty settlements, and inter-branch escalations.
"""

from datetime import datetime, date
import uuid

from backend.extensions import db
from backend.models import Technician, User
from backend.domains.branch_ops.analytics import compute_branch_scorecard, get_network_overview
from backend.domains.branch_ops.capacity_scheduler import (
    find_nearest_active_branches,
    get_7day_utilization_forecast,
    release_bays,
    reserve_bays,
    upsert_capacity_window,
)
from backend.domains.branch_ops.models import (
    BranchEscalationTransfer,
    BranchRoyaltySettlement,
    BranchStaffAssignment,
    ServiceBranch,
)
from backend.domains.branch_ops.royalty_engine import (
    calculate_royalty_breakdown,
    export_royalties_csv,
    serialize_breakdown_preview,
)
from backend.domains.branch_ops.validators import (
    BranchConflictError,
    BranchStateError,
    BranchValidationError,
    normalize_state_code,
    validate_allocation_pct,
    validate_branch_code,
    validate_branch_status_transition,
    validate_branch_type,
    validate_escalation_priority,
    validate_escalation_status_transition,
    validate_geo_coordinates,
    validate_gstin,
    validate_operating_hours,
    validate_percentage,
    validate_period_month,
    validate_pincode,
    validate_role_title,
    validate_settlement_status_transition,
    validate_shift_window,
)


def _get_branch_or_404(branch_id: int) -> ServiceBranch:
    branch = db.session.get(ServiceBranch, branch_id)
    if not branch:
        raise LookupError(f"ServiceBranch {branch_id} not found.")
    return branch


class BranchOpsService:
    """Service layer for multi-branch and franchise hub management."""

    @staticmethod
    def create_branch(payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise BranchValidationError("JSON payload must be an object.")

        branch_code = validate_branch_code(payload.get('branch_code'))
        if ServiceBranch.query.filter_by(branch_code=branch_code).first():
            raise BranchConflictError(f"Branch code '{branch_code}' already exists.")

        name = str(payload.get('name') or '').strip()
        if len(name) < 3 or len(name) > 140:
            raise BranchValidationError("Branch name must be between 3 and 140 characters.")

        city = str(payload.get('city') or '').strip()
        if len(city) < 2 or len(city) > 100:
            raise BranchValidationError("City must be between 2 and 100 characters.")

        branch_type = validate_branch_type(payload.get('branch_type', 'FRANCHISE'))
        state_code = normalize_state_code(payload.get('state_code'))
        pincode = validate_pincode(payload.get('pincode'))
        lat, lon = validate_geo_coordinates(payload.get('latitude'), payload.get('longitude'))
        gstin = validate_gstin(payload.get('gstin'), state_code=state_code)
        op_hours_json = validate_operating_hours(payload.get('operating_hours') or payload.get('operating_hours_json'))

        try:
            daily_bays = int(payload.get('daily_bay_capacity', 8))
            radius_km = float(payload.get('service_radius_km', 15.0))
        except (TypeError, ValueError) as exc:
            raise BranchValidationError("daily_bay_capacity and service_radius_km must be numeric.") from exc

        if daily_bays < 1 or daily_bays > 500:
            raise BranchValidationError("daily_bay_capacity must be between 1 and 500.")
        if radius_km <= 0 or radius_km > 250:
            raise BranchValidationError("service_radius_km must be between 0.1 and 250 km.")

        royalty_pct = validate_percentage(payload.get('royalty_rate_pct', 12.00), 'royalty_rate_pct', 0, 50)
        mkt_pct = validate_percentage(payload.get('marketing_fund_pct', 2.00), 'marketing_fund_pct', 0, 25)
        tds_pct = validate_percentage(payload.get('tds_rate_pct', 5.00), 'tds_rate_pct', 0, 30)

        manager_id = payload.get('manager_user_id')
        if manager_id is not None:
            manager = db.session.get(User, int(manager_id))
            if not manager:
                raise BranchValidationError(f"manager_user_id {manager_id} does not exist.")
            manager_id = manager.id

        initial_status = str(payload.get('status') or 'ONBOARDING').strip().upper()
        if initial_status not in ('ONBOARDING', 'ACTIVE'):
            raise BranchValidationError("Initial status must be ONBOARDING or ACTIVE.")

        branch = ServiceBranch(
            branch_code=branch_code,
            name=name,
            branch_type=branch_type,
            city=city,
            state_code=state_code,
            pincode=pincode,
            latitude=lat,
            longitude=lon,
            gstin=gstin,
            service_radius_km=radius_km,
            daily_bay_capacity=daily_bays,
            operating_hours_json=op_hours_json,
            manager_user_id=manager_id,
            status=initial_status,
            royalty_rate_pct=royalty_pct,
            marketing_fund_pct=mkt_pct,
            tds_rate_pct=tds_pct,
        )
        db.session.add(branch)
        db.session.commit()
        return branch.to_dict()

    @staticmethod
    def list_branches(status: str | None = None, city: str | None = None, branch_type: str | None = None, public_view: bool = False) -> list[dict]:
        query = ServiceBranch.query
        if status:
            query = query.filter_by(status=status.strip().upper())
        if city:
            query = query.filter(ServiceBranch.city.ilike(f"%{city.strip()}%"))
        if branch_type:
            query = query.filter_by(branch_type=branch_type.strip().upper())
        branches = query.order_by(ServiceBranch.id.asc()).all()
        return [b.to_dict(public_view=public_view) for b in branches]

    @staticmethod
    def get_branch_detail(branch_id: int) -> dict:
        branch = _get_branch_or_404(branch_id)
        data = branch.to_dict()
        staff = BranchStaffAssignment.query.filter_by(branch_id=branch.id).order_by(BranchStaffAssignment.id.asc()).all()
        data['staff'] = [s.to_dict() for s in staff]
        data['forecast_7d'] = get_7day_utilization_forecast(branch.id)
        data['scorecard'] = compute_branch_scorecard(branch)
        return data

    @staticmethod
    def update_branch_status(branch_id: int, next_status: str) -> dict:
        branch = _get_branch_or_404(branch_id)
        target = validate_branch_status_transition(branch.status, next_status)
        branch.status = target
        branch.updated_at = datetime.utcnow()
        db.session.commit()
        return branch.to_dict()

    @staticmethod
    def assign_staff(branch_id: int, payload: dict) -> dict:
        branch = _get_branch_or_404(branch_id)
        if branch.status == 'CLOSED':
            raise BranchStateError("Cannot assign staff to a CLOSED branch.")

        try:
            tech_id = int(payload.get('technician_id'))
        except (TypeError, ValueError) as exc:
            raise BranchValidationError("technician_id must be a valid integer.") from exc

        tech = db.session.get(Technician, tech_id)
        if not tech:
            raise LookupError(f"Technician {tech_id} not found.")

        role_title = validate_role_title(payload.get('role_title', 'FIELD_TECH'))
        shift_window = validate_shift_window(payload.get('shift_window', 'FULL_DAY'))
        allocation_pct = validate_allocation_pct(payload.get('allocation_pct', 100))
        is_primary = bool(payload.get('is_primary', True))

        existing = BranchStaffAssignment.query.filter_by(
            branch_id=branch.id,
            technician_id=tech_id,
            status='ACTIVE',
        ).first()
        if existing:
            raise BranchConflictError(f"Technician {tech_id} is already actively assigned to branch {branch.branch_code}.")

        total_active_alloc = sum(
            a.allocation_pct
            for a in BranchStaffAssignment.query.filter_by(technician_id=tech_id, status='ACTIVE').all()
        )
        if total_active_alloc + allocation_pct > 100:
            raise BranchConflictError(
                f"Technician {tech_id} cumulative active allocation ({total_active_alloc}% + {allocation_pct}%) exceeds 100%."
            )

        assignment = BranchStaffAssignment(
            branch_id=branch.id,
            technician_id=tech_id,
            role_title=role_title,
            allocation_pct=allocation_pct,
            shift_window=shift_window,
            is_primary=is_primary,
            status='ACTIVE',
            effective_from=date.today(),
        )
        db.session.add(assignment)
        db.session.commit()
        return assignment.to_dict()

    @staticmethod
    def relieve_staff(branch_id: int, assignment_id: int) -> dict:
        _get_branch_or_404(branch_id)
        assignment = BranchStaffAssignment.query.filter_by(id=assignment_id, branch_id=branch_id).first()
        if not assignment:
            raise LookupError(f"Staff assignment {assignment_id} not found for branch {branch_id}.")
        if assignment.status == 'RELIEVED':
            raise BranchStateError("Staff assignment is already RELIEVED.")
        assignment.status = 'RELIEVED'
        assignment.effective_to = date.today()
        db.session.commit()
        return assignment.to_dict()

    @staticmethod
    def preview_royalty(branch_id: int, gross_revenue, parts_passthrough=0, apply_volume_tiers: bool = True) -> dict:
        branch = _get_branch_or_404(branch_id)
        breakdown = calculate_royalty_breakdown(
            gross_revenue=gross_revenue,
            parts_passthrough=parts_passthrough,
            royalty_rate_pct=branch.royalty_rate_pct,
            marketing_fund_pct=branch.marketing_fund_pct,
            tds_rate_pct=branch.tds_rate_pct,
            apply_volume_tiers=apply_volume_tiers,
        )
        return serialize_breakdown_preview(breakdown)

    @staticmethod
    def create_royalty_settlement(branch_id: int, payload: dict, actor_user_id: int | None = None) -> dict:
        branch = _get_branch_or_404(branch_id)
        if branch.status not in ('ACTIVE', 'SUSPENDED'):
            raise BranchStateError(f"Branch '{branch.branch_code}' cannot generate settlements in status '{branch.status}'.")

        period_month = validate_period_month(payload.get('period_month'))
        duplicate = BranchRoyaltySettlement.query.filter_by(branch_id=branch.id, period_month=period_month).first()
        if duplicate:
            raise BranchConflictError(f"Settlement already exists for branch {branch.branch_code} in {period_month}.")

        breakdown = calculate_royalty_breakdown(
            gross_revenue=payload.get('gross_revenue'),
            parts_passthrough=payload.get('parts_passthrough', 0),
            royalty_rate_pct=branch.royalty_rate_pct,
            marketing_fund_pct=branch.marketing_fund_pct,
            tds_rate_pct=branch.tds_rate_pct,
            apply_volume_tiers=bool(payload.get('apply_volume_tiers', True)),
        )

        code = f"ROY-{branch.branch_code}-{period_month.replace('-', '')}-{uuid.uuid4().hex[:4].upper()}"
        settlement = BranchRoyaltySettlement(
            settlement_code=code,
            branch_id=branch.id,
            period_month=period_month,
            gross_revenue=breakdown['gross_revenue'],
            parts_passthrough=breakdown['parts_passthrough'],
            commissionable_revenue=breakdown['commissionable_revenue'],
            royalty_fee=breakdown['royalty_fee'],
            marketing_fee=breakdown['marketing_fee'],
            gst_on_fees=breakdown['gst_on_fees'],
            tds_withheld=breakdown['tds_withheld'],
            net_franchise_remittance=breakdown['net_franchise_remittance'],
            status='DRAFT',
            created_by_user_id=actor_user_id,
        )
        db.session.add(settlement)
        db.session.commit()
        return settlement.to_dict()

    @staticmethod
    def transition_settlement(settlement_id: int, next_status: str, utr_reference: str | None = None) -> dict:
        settlement = db.session.get(BranchRoyaltySettlement, settlement_id)
        if not settlement:
            raise LookupError(f"Royalty settlement {settlement_id} not found.")

        target = validate_settlement_status_transition(settlement.status, next_status)
        if target == 'SETTLED':
            utr = str(utr_reference or '').strip()
            if len(utr) < 6:
                raise BranchValidationError("A valid utr_reference (>= 6 chars) is required to mark SETTLED.")
            settlement.utr_reference = utr[:64]
            settlement.settled_at = datetime.utcnow()

        settlement.status = target
        db.session.commit()
        return settlement.to_dict()

    @staticmethod
    def list_settlements(branch_id: int | None = None, period_month: str | None = None) -> list[dict]:
        query = BranchRoyaltySettlement.query
        if branch_id is not None:
            query = query.filter_by(branch_id=branch_id)
        if period_month:
            query = query.filter_by(period_month=validate_period_month(period_month))
        items = query.order_by(BranchRoyaltySettlement.id.desc()).all()
        return [s.to_dict() for s in items]

    @staticmethod
    def export_settlements_csv(branch_id: int | None = None, period_month: str | None = None) -> str:
        query = BranchRoyaltySettlement.query
        if branch_id is not None:
            query = query.filter_by(branch_id=branch_id)
        if period_month:
            query = query.filter_by(period_month=validate_period_month(period_month))
        return export_royalties_csv(query.order_by(BranchRoyaltySettlement.id.asc()).all())

    @staticmethod
    def create_escalation(payload: dict) -> dict:
        booking_id = str(payload.get('booking_id') or '').strip()
        reason = str(payload.get('reason') or '').strip()
        if not booking_id or len(booking_id) > 40:
            raise BranchValidationError("booking_id (1-40 chars) is required.")
        if len(reason) < 5:
            raise BranchValidationError("Escalation reason must be at least 5 characters.")

        try:
            from_id = int(payload.get('from_branch_id'))
            to_id = int(payload.get('to_branch_id'))
        except (TypeError, ValueError) as exc:
            raise BranchValidationError("from_branch_id and to_branch_id must be integers.") from exc

        if from_id == to_id:
            raise BranchValidationError("from_branch_id and to_branch_id must refer to different branches.")

        from_branch = _get_branch_or_404(from_id)
        to_branch = _get_branch_or_404(to_id)
        if to_branch.status != 'ACTIVE':
            raise BranchStateError(f"Target branch '{to_branch.branch_code}' must be ACTIVE to accept escalations.")

        priority = validate_escalation_priority(payload.get('priority', 'NORMAL'))
        transfer = BranchEscalationTransfer(
            booking_id=booking_id,
            from_branch_id=from_branch.id,
            to_branch_id=to_branch.id,
            reason=reason,
            priority=priority,
            status='REQUESTED',
        )
        db.session.add(transfer)
        db.session.commit()
        return transfer.to_dict()

    @staticmethod
    def decide_escalation(escalation_id: int, next_status: str, actor_user_id: int | None = None) -> dict:
        transfer = db.session.get(BranchEscalationTransfer, escalation_id)
        if not transfer:
            raise LookupError(f"Escalation transfer {escalation_id} not found.")
        target = validate_escalation_status_transition(transfer.status, next_status)
        transfer.status = target
        transfer.decided_by_user_id = actor_user_id
        transfer.updated_at = datetime.utcnow()
        db.session.commit()
        return transfer.to_dict()

    @staticmethod
    def configure_capacity(branch_id: int, payload: dict) -> dict:
        window = upsert_capacity_window(
            branch_id=branch_id,
            window_date=payload.get('window_date'),
            slot_name=payload.get('slot_name'),
            total_bays=payload.get('total_bays'),
            blocked_bays=payload.get('blocked_bays', 0),
            hold_reason=payload.get('hold_reason'),
        )
        return window.to_dict()

    @staticmethod
    def reserve_branch_bays(branch_id: int, payload: dict) -> dict:
        window = reserve_bays(
            branch_id=branch_id,
            window_date=payload.get('window_date'),
            slot_name=payload.get('slot_name'),
            bays=payload.get('bays', 1),
        )
        return window.to_dict()

    @staticmethod
    def release_branch_bays(branch_id: int, payload: dict) -> dict:
        window = release_bays(
            branch_id=branch_id,
            window_date=payload.get('window_date'),
            slot_name=payload.get('slot_name'),
            bays=payload.get('bays', 1),
        )
        return window.to_dict()

    @staticmethod
    def nearest_branches(lat=None, lon=None, pincode=None, limit: int = 5) -> list[dict]:
        return find_nearest_active_branches(lat=lat, lon=lon, pincode=pincode, limit=limit)

    @staticmethod
    def network_overview() -> dict:
        return get_network_overview()
