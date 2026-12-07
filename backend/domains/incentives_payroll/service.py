"""
FIXCONNECT - Incentives & Payroll Service Layer
Manages incentive tiers, technician bonus/deduction ledger entries,
monthly payout slip generation, RBAC/IDOR enforcement, and payout settlement.
"""

from datetime import datetime, timezone
from decimal import Decimal
import uuid

from backend.extensions import db
from backend.models import User
from backend.domains.incentives_payroll.models import (
    ADJUSTMENT_TYPES,
    IncentiveRuleTier,
    MonthlyPayoutSlip,
    TechnicianAdjustmentEntry,
)
from backend.domains.incentives_payroll.payroll_engine import (
    CANONICAL_TIERS,
    calculate_monthly_payout,
    export_slips_csv,
)
from backend.domains.incentives_payroll.validators import (
    ENTITY_TYPES,
    PayrollForbiddenError,
    PayrollNotFoundError,
    PayrollStateError,
    PayrollValidationError,
    SLIP_STATUSES,
    parse_decimal,
    parse_int,
    validate_enum,
    validate_pay_month,
    validate_slip_transition,
    validate_tier_code,
    validate_utr,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _require_technician_user(technician_id: int) -> User:
    user = db.session.get(User, technician_id)
    if not user or (user.role or '').upper() != 'TECHNICIAN':
        raise PayrollNotFoundError(f"Technician user {technician_id} not found.")
    return user


class PayrollService:
    """Orchestration service for technician incentives, adjustments, and monthly payout slips."""

    @staticmethod
    def sync_default_tiers() -> list[dict]:
        """Idempotently seeds or updates the canonical SILVER, GOLD, and PLATINUM incentive tiers."""
        for spec in CANONICAL_TIERS:
            tier = IncentiveRuleTier.query.filter_by(tier_code=spec['tier_code']).first()
            if not tier:
                tier = IncentiveRuleTier(
                    tier_code=spec['tier_code'],
                    tier_name=spec['tier_name'],
                    min_sla_pct=spec['min_sla_pct'],
                    min_jobs_completed=spec['min_jobs_completed'],
                    bonus_per_job=spec['bonus_per_job'],
                    streak_multiplier_pct=spec['streak_multiplier_pct'],
                    active=True,
                )
                db.session.add(tier)
            else:
                tier.tier_name = spec['tier_name']
                tier.min_sla_pct = spec['min_sla_pct']
                tier.min_jobs_completed = spec['min_jobs_completed']
                tier.bonus_per_job = spec['bonus_per_job']
                tier.streak_multiplier_pct = spec['streak_multiplier_pct']
                tier.active = True
        db.session.commit()
        return PayrollService.list_tiers(active_only=False)

    @staticmethod
    def upsert_tier(payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise PayrollValidationError("JSON object required.")
        tier_code = validate_tier_code(payload.get('tier_code'))
        tier_name = str(payload.get('tier_name') or '').strip()
        if len(tier_name) < 2:
            raise PayrollValidationError("tier_name is required.")
        min_sla_pct = parse_decimal(payload.get('min_sla_pct'), 'min_sla_pct', Decimal('0.00'), Decimal('100.00'))
        min_jobs = parse_int(payload.get('min_jobs_completed', 1), 'min_jobs_completed', min_val=0)
        bonus_per_job = parse_decimal(payload.get('bonus_per_job'), 'bonus_per_job', Decimal('0.00'))
        streak_mult = parse_decimal(
            payload.get('streak_multiplier_pct', '0.00'),
            'streak_multiplier_pct',
            Decimal('0.00'),
            Decimal('100.00'),
        )
        active = bool(payload.get('active', True))

        tier = IncentiveRuleTier.query.filter_by(tier_code=tier_code).first()
        if not tier:
            tier = IncentiveRuleTier(
                tier_code=tier_code,
                tier_name=tier_name,
                min_sla_pct=min_sla_pct,
                min_jobs_completed=min_jobs,
                bonus_per_job=bonus_per_job,
                streak_multiplier_pct=streak_mult,
                active=active,
            )
            db.session.add(tier)
        else:
            tier.tier_name = tier_name
            tier.min_sla_pct = min_sla_pct
            tier.min_jobs_completed = min_jobs
            tier.bonus_per_job = bonus_per_job
            tier.streak_multiplier_pct = streak_mult
            tier.active = active

        db.session.commit()
        return tier.to_dict()

    @staticmethod
    def list_tiers(active_only: bool = True) -> list[dict]:
        query = IncentiveRuleTier.query
        if active_only:
            query = query.filter_by(active=True)
        rows = query.order_by(IncentiveRuleTier.min_sla_pct.asc(), IncentiveRuleTier.id.asc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def record_adjustment(payload: dict, actor_user_id: int) -> dict:
        if not isinstance(payload, dict):
            raise PayrollValidationError("JSON object required.")
        tech_id = parse_int(payload.get('technician_id'), 'technician_id', min_val=1)
        _require_technician_user(tech_id)
        pay_month = validate_pay_month(payload.get('pay_month'))
        entry_type = validate_enum(payload.get('entry_type'), ADJUSTMENT_TYPES, 'entry_type')
        amount = parse_decimal(payload.get('amount'), 'amount', Decimal('0.01'))
        description = str(payload.get('description') or '').strip()
        if len(description) < 3:
            raise PayrollValidationError("description must be at least 3 characters.")

        entry_ref = f"ADJ-{pay_month.replace('-', '')}-{uuid.uuid4().hex[:6].upper()}"
        entry = TechnicianAdjustmentEntry(
            entry_ref=entry_ref,
            technician_id=tech_id,
            pay_month=pay_month,
            entry_type=entry_type,
            amount=amount,
            description=description[:255],
            approved_by_user_id=actor_user_id,
        )
        db.session.add(entry)
        db.session.commit()
        return entry.to_dict()

    @staticmethod
    def list_adjustments(
        actor_user_id: int,
        actor_role: str,
        technician_id: int | None = None,
        pay_month: str | None = None,
        entry_type: str | None = None,
    ) -> list[dict]:
        role_upper = (actor_role or '').upper()
        if role_upper != 'ADMIN':
            if technician_id is not None and technician_id != actor_user_id:
                raise PayrollForbiddenError("Technicians can only inspect their own adjustment entries.")
            technician_id = actor_user_id

        query = TechnicianAdjustmentEntry.query
        if technician_id is not None:
            query = query.filter_by(technician_id=technician_id)
        if pay_month:
            query = query.filter_by(pay_month=validate_pay_month(pay_month))
        if entry_type:
            query = query.filter_by(entry_type=validate_enum(entry_type, ADJUSTMENT_TYPES, 'entry_type'))
        return [row.to_dict() for row in query.order_by(TechnicianAdjustmentEntry.id.desc()).all()]

    @staticmethod
    def _compute_for_payload(payload: dict) -> tuple[int, str, dict]:
        if not isinstance(payload, dict):
            raise PayrollValidationError("JSON object required.")
        tech_id = parse_int(payload.get('technician_id'), 'technician_id', min_val=1)
        _require_technician_user(tech_id)
        pay_month = validate_pay_month(payload.get('pay_month'))
        completed_jobs = parse_int(payload.get('completed_jobs'), 'completed_jobs', min_val=0)
        sla_pct = parse_decimal(
            payload.get('sla_compliance_pct'),
            'sla_compliance_pct',
            Decimal('0.00'),
            Decimal('100.00'),
        )
        base_payout = parse_decimal(payload.get('base_payout'), 'base_payout', Decimal('0.00'))
        streak_passes = parse_int(payload.get('consecutive_sla_passes', 0), 'consecutive_sla_passes', min_val=0)
        ftf_count = parse_int(
            payload.get('first_time_fix_count', 0),
            'first_time_fix_count',
            min_val=0,
            max_val=completed_jobs,
        )
        entity_type = validate_enum(payload.get('entity_type'), ENTITY_TYPES, 'entity_type', default='INDIVIDUAL')
        pan_verified = bool(payload.get('pan_verified', True))
        enforce_thresholds = bool(payload.get('enforce_thresholds', False))
        annual_cum = parse_decimal(
            payload.get('annual_cumulative_before', '0.00'),
            'annual_cumulative_before',
            Decimal('0.00'),
        )
        extra_deductions = parse_decimal(
            payload.get('extra_deductions', '0.00'),
            'extra_deductions',
            Decimal('0.00'),
        )

        db_tiers = IncentiveRuleTier.query.filter_by(active=True).all()
        tiers = db_tiers if db_tiers else list(CANONICAL_TIERS)
        adjustments = TechnicianAdjustmentEntry.query.filter_by(
            technician_id=tech_id,
            pay_month=pay_month,
        ).all()

        calc = calculate_monthly_payout(
            base_payout=base_payout,
            completed_jobs=completed_jobs,
            sla_compliance_pct=sla_pct,
            consecutive_sla_passes=streak_passes,
            first_time_fix_count=ftf_count,
            tiers=tiers,
            adjustments=adjustments,
            entity_type=entity_type,
            pan_verified=pan_verified,
            enforce_thresholds=enforce_thresholds,
            annual_cumulative_before=annual_cum,
            extra_deductions=extra_deductions,
        )
        return tech_id, pay_month, calc

    @staticmethod
    def preview_payout(payload: dict) -> dict:
        tech_id, pay_month, calc = PayrollService._compute_for_payload(payload)
        return {
            'technician_id': tech_id,
            'pay_month': pay_month,
            'completed_jobs': calc['completed_jobs'],
            'sla_compliance_pct': float(calc['sla_compliance_pct']),
            'base_payout': float(calc['base_payout']),
            'incentive_bonus_total': float(calc['incentive_bonus_total']),
            'deductions_total': float(calc['deductions_total']),
            'gross_payout': float(calc['gross_payout']),
            'tds_194c_deducted': float(calc['tds_194c_deducted']),
            'net_payable': float(calc['net_payable']),
            'tier_achieved': calc['tier_achieved'],
            'breakdown': calc['breakdown'],
        }

    @staticmethod
    def generate_payout_slip(payload: dict, actor_user_id: int) -> dict:
        tech_id, pay_month, calc = PayrollService._compute_for_payload(payload)

        existing = MonthlyPayoutSlip.query.filter(
            MonthlyPayoutSlip.technician_id == tech_id,
            MonthlyPayoutSlip.pay_month == pay_month,
            MonthlyPayoutSlip.status != 'VOIDED',
        ).first()
        if existing:
            raise PayrollStateError(
                f"Active payout slip {existing.slip_number} ({existing.status}) already exists for technician {tech_id} in {pay_month}."
            )

        slip_number = f"PAY-{pay_month.replace('-', '')}-T{tech_id}-{uuid.uuid4().hex[:4].upper()}"
        slip = MonthlyPayoutSlip(
            slip_number=slip_number,
            technician_id=tech_id,
            pay_month=pay_month,
            completed_jobs=calc['completed_jobs'],
            sla_compliance_pct=calc['sla_compliance_pct'],
            base_payout=calc['base_payout'],
            incentive_bonus_total=calc['incentive_bonus_total'],
            deductions_total=calc['deductions_total'],
            gross_payout=calc['gross_payout'],
            tds_194c_deducted=calc['tds_194c_deducted'],
            net_payable=calc['net_payable'],
            tier_achieved=calc['tier_achieved'],
            status='DRAFT',
            generated_by_user_id=actor_user_id,
        )
        db.session.add(slip)
        db.session.commit()

        result = slip.to_dict()
        result['breakdown'] = calc['breakdown']
        return result

    @staticmethod
    def list_slips(
        actor_user_id: int,
        actor_role: str,
        technician_id: int | None = None,
        pay_month: str | None = None,
        status: str | None = None,
    ) -> list[dict]:
        role_upper = (actor_role or '').upper()
        if role_upper != 'ADMIN':
            if technician_id is not None and technician_id != actor_user_id:
                raise PayrollForbiddenError("Technicians can only view their own payout slips.")
            technician_id = actor_user_id

        query = MonthlyPayoutSlip.query
        if technician_id is not None:
            query = query.filter_by(technician_id=technician_id)
        if pay_month:
            query = query.filter_by(pay_month=validate_pay_month(pay_month))
        if status:
            query = query.filter_by(status=validate_enum(status, SLIP_STATUSES, 'status'))
        return [row.to_dict() for row in query.order_by(MonthlyPayoutSlip.id.desc()).all()]

    @staticmethod
    def get_slip(slip_id: int, actor_user_id: int, actor_role: str) -> dict:
        slip = db.session.get(MonthlyPayoutSlip, slip_id)
        if not slip:
            raise PayrollNotFoundError(f"Payout slip {slip_id} not found.")
        if (actor_role or '').upper() != 'ADMIN' and slip.technician_id != actor_user_id:
            raise PayrollForbiddenError("You are not authorized to view another technician's payout slip.")

        adjustments = TechnicianAdjustmentEntry.query.filter_by(
            technician_id=slip.technician_id,
            pay_month=slip.pay_month,
        ).order_by(TechnicianAdjustmentEntry.id.asc()).all()

        data = slip.to_dict()
        data['adjustments'] = [a.to_dict() for a in adjustments]
        return data

    @staticmethod
    def transition_slip(
        slip_id: int,
        next_status: str | None,
        utr_reference: str | None = None,
        actor_user_id: int | None = None,
    ) -> dict:
        slip = db.session.get(MonthlyPayoutSlip, slip_id)
        if not slip:
            raise PayrollNotFoundError(f"Payout slip {slip_id} not found.")

        target = validate_slip_transition(slip.status, next_status)
        if target == 'PAID':
            slip.utr_reference = validate_utr(utr_reference)
            slip.paid_at = _utcnow()
        slip.status = target
        db.session.commit()
        return slip.to_dict()

    @staticmethod
    def get_summary(
        actor_user_id: int,
        actor_role: str,
        pay_month: str | None = None,
        technician_id: int | None = None,
    ) -> dict:
        role_upper = (actor_role or '').upper()
        if role_upper != 'ADMIN':
            if technician_id is not None and technician_id != actor_user_id:
                raise PayrollForbiddenError("Technicians can only view their own payroll summary.")
            technician_id = actor_user_id

        query = MonthlyPayoutSlip.query
        if technician_id is not None:
            query = query.filter_by(technician_id=technician_id)
        if pay_month:
            query = query.filter_by(pay_month=validate_pay_month(pay_month))

        slips = query.all()
        status_counts = {s: 0 for s in SLIP_STATUSES}
        gross_total = Decimal('0.00')
        bonus_total = Decimal('0.00')
        ded_total = Decimal('0.00')
        tds_total = Decimal('0.00')
        net_total = Decimal('0.00')

        for slip in slips:
            status_counts[slip.status] = status_counts.get(slip.status, 0) + 1
            if slip.status != 'VOIDED':
                gross_total += Decimal(str(slip.gross_payout or 0))
                bonus_total += Decimal(str(slip.incentive_bonus_total or 0))
                ded_total += Decimal(str(slip.deductions_total or 0))
                tds_total += Decimal(str(slip.tds_194c_deducted or 0))
                net_total += Decimal(str(slip.net_payable or 0))

        return {
            'total_slips': len(slips),
            'active_slips': len(slips) - status_counts.get('VOIDED', 0),
            'status_counts': status_counts,
            'gross_payout_total': float(gross_total.quantize(Decimal('0.01'))),
            'incentive_bonus_total': float(bonus_total.quantize(Decimal('0.01'))),
            'deductions_total': float(ded_total.quantize(Decimal('0.01'))),
            'tds_194c_total': float(tds_total.quantize(Decimal('0.01'))),
            'net_payable_total': float(net_total.quantize(Decimal('0.01'))),
        }

    @staticmethod
    def export_csv(pay_month: str | None = None) -> str:
        query = MonthlyPayoutSlip.query
        if pay_month:
            query = query.filter_by(pay_month=validate_pay_month(pay_month))
        rows = query.order_by(MonthlyPayoutSlip.id.desc()).all()
        return export_slips_csv(rows)
