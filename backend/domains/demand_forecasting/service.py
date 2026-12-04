"""
FIXCONNECT - Spare Parts Demand Forecasting & Auto-Replenishment Service
"""

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional
import uuid

from backend.extensions import db
from backend.domains.demand_forecasting.forecast_engine import (
    classify_abc_portfolio,
    classify_abc_single,
    classify_xyz,
    compute_annual_usage_value,
    compute_safety_stock_and_rop,
    compute_seasonal_forecast,
    compute_wilson_eoq,
    evaluate_replenishment_urgency,
    get_abc_xyz_policy,
)
from backend.domains.demand_forecasting.models import (
    ABC_CLASSES,
    AutoReplenishmentProposal,
    DemandForecastRun,
    PROPOSAL_STATUSES,
    SEASONAL_CATEGORIES,
    SpareDemandProfile,
    URGENCY_LEVELS,
    XYZ_CLASSES,
)
from backend.domains.demand_forecasting.validators import (
    DemandForecastError,
    validate_forecast_request,
    validate_profile_payload,
    validate_proposal_decision,
    validate_stock_adjustment,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


def _serialize_replenishment_status(eval_result: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(eval_result)
    out['estimated_order_value'] = float(out['estimated_order_value'])
    return out


class DemandForecastingService:
    """Business service for spare demand profiles, seasonal runs, ABC-XYZ matrix & replenishment."""

    @staticmethod
    def _recompute_profile_metrics(profile: SpareDemandProfile, service_level: float = 0.95) -> Dict[str, Any]:
        ss_rop = compute_safety_stock_and_rop(
            avg_daily_demand=profile.avg_daily_demand,
            demand_std_dev=profile.demand_std_dev,
            lead_time_days=profile.lead_time_days,
            lead_time_std_dev=profile.lead_time_std_dev,
            service_level=service_level,
        )
        eoq = compute_wilson_eoq(
            avg_daily_demand=profile.avg_daily_demand,
            ordering_cost=Decimal(profile.ordering_cost),
            unit_cost=Decimal(profile.unit_cost),
            holding_rate_pct=Decimal(profile.holding_rate_pct),
        )
        annual_val = compute_annual_usage_value(profile.avg_daily_demand, Decimal(profile.unit_cost))
        abc_cls = classify_abc_single(annual_val)
        xyz_cls, cv = classify_xyz(profile.avg_daily_demand, profile.demand_std_dev)

        profile.safety_stock_units = int(ss_rop['safety_stock_units'])
        profile.reorder_point_units = int(ss_rop['reorder_point_rop_units'])
        profile.eoq_units = int(eoq)
        profile.annual_usage_value = annual_val
        profile.abc_class = abc_cls
        profile.xyz_class = xyz_cls

        urgency = evaluate_replenishment_urgency(
            current_on_hand=profile.current_on_hand,
            safety_stock_units=profile.safety_stock_units,
            reorder_point_units=profile.reorder_point_units,
            eoq_units=profile.eoq_units,
            avg_daily_demand=profile.avg_daily_demand,
            lead_time_days=profile.lead_time_days,
            unit_cost=Decimal(profile.unit_cost),
            abc_class=profile.abc_class,
        )

        return {
            'z_score_multiplier': ss_rop['z_score_multiplier'],
            'service_level_target': ss_rop['service_level_target'],
            'expected_lead_time_demand': ss_rop['expected_lead_time_demand'],
            'coefficient_of_variation': cv,
            'policy': get_abc_xyz_policy(profile.abc_class, profile.xyz_class),
            'replenishment_status': _serialize_replenishment_status(urgency),
        }

    @staticmethod
    def create_profile(payload: Dict[str, Any]) -> Dict[str, Any]:
        clean = validate_profile_payload(payload, partial=False)
        if SpareDemandProfile.query.filter_by(sku=clean['sku']).first():
            raise DemandForecastError(f"Profile for SKU '{clean['sku']}' already exists", status_code=409)

        service_level = clean.pop('service_level', 0.95)
        profile = SpareDemandProfile(**clean)
        metrics = DemandForecastingService._recompute_profile_metrics(profile, service_level=service_level)

        db.session.add(profile)
        db.session.commit()
        return {'profile': profile.to_dict(), 'metrics': metrics}

    @staticmethod
    def update_profile(profile_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        profile = db.session.get(SpareDemandProfile, profile_id)
        if not profile:
            raise DemandForecastError(f"SpareDemandProfile {profile_id} not found", status_code=404)

        clean = validate_profile_payload(payload, partial=True)
        if 'sku' in clean and clean['sku'] != profile.sku:
            if SpareDemandProfile.query.filter_by(sku=clean['sku']).first():
                raise DemandForecastError(f"Profile for SKU '{clean['sku']}' already exists", status_code=409)

        service_level = clean.pop('service_level', 0.95)
        for field, val in clean.items():
            setattr(profile, field, val)

        metrics = DemandForecastingService._recompute_profile_metrics(profile, service_level=service_level)
        db.session.commit()
        return {'profile': profile.to_dict(), 'metrics': metrics}

    @staticmethod
    def adjust_stock(profile_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        profile = db.session.get(SpareDemandProfile, profile_id)
        if not profile:
            raise DemandForecastError(f"SpareDemandProfile {profile_id} not found", status_code=404)

        new_on_hand = validate_stock_adjustment(payload, profile.current_on_hand)
        profile.current_on_hand = new_on_hand
        db.session.commit()

        urgency = evaluate_replenishment_urgency(
            current_on_hand=profile.current_on_hand,
            safety_stock_units=profile.safety_stock_units,
            reorder_point_units=profile.reorder_point_units,
            eoq_units=profile.eoq_units,
            avg_daily_demand=profile.avg_daily_demand,
            lead_time_days=profile.lead_time_days,
            unit_cost=Decimal(profile.unit_cost),
            abc_class=profile.abc_class,
        )
        return {
            'profile': profile.to_dict(),
            'replenishment_status': _serialize_replenishment_status(urgency),
        }

    @staticmethod
    def list_profiles(
        *,
        seasonal_category: Optional[str] = None,
        warehouse_code: Optional[str] = None,
        abc_class: Optional[str] = None,
        xyz_class: Optional[str] = None,
        below_rop: Optional[bool] = None,
        active_only: bool = True,
    ) -> List[Dict[str, Any]]:
        query = SpareDemandProfile.query
        if active_only:
            query = query.filter_by(active=True)
        if seasonal_category:
            cat = seasonal_category.strip().upper()
            if cat not in SEASONAL_CATEGORIES:
                raise DemandForecastError(f"seasonal_category must be one of {SEASONAL_CATEGORIES}")
            query = query.filter_by(seasonal_category=cat)
        if warehouse_code:
            query = query.filter_by(warehouse_code=warehouse_code.strip().upper())
        if abc_class:
            abc = abc_class.strip().upper()
            if abc not in ABC_CLASSES:
                raise DemandForecastError(f"abc_class must be one of {ABC_CLASSES}")
            query = query.filter_by(abc_class=abc)
        if xyz_class:
            xyz = xyz_class.strip().upper()
            if xyz not in XYZ_CLASSES:
                raise DemandForecastError(f"xyz_class must be one of {XYZ_CLASSES}")
            query = query.filter_by(xyz_class=xyz)

        rows = query.order_by(SpareDemandProfile.annual_usage_value.desc(), SpareDemandProfile.sku.asc()).all()
        if below_rop is True:
            rows = [r for r in rows if r.current_on_hand <= r.reorder_point_units]
        elif below_rop is False:
            rows = [r for r in rows if r.current_on_hand > r.reorder_point_units]
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_profile_detail(profile_id: int) -> Dict[str, Any]:
        profile = db.session.get(SpareDemandProfile, profile_id)
        if not profile:
            raise DemandForecastError(f"SpareDemandProfile {profile_id} not found", status_code=404)

        latest_run = (
            DemandForecastRun.query
            .filter_by(profile_id=profile.id)
            .order_by(DemandForecastRun.created_at.desc(), DemandForecastRun.id.desc())
            .first()
        )
        latest_months = []
        if latest_run:
            latest_months = [
                r.to_dict()
                for r in DemandForecastRun.query
                .filter_by(profile_id=profile.id, run_ref=latest_run.run_ref)
                .order_by(DemandForecastRun.forecast_month_num.asc())
                .all()
            ]

        proposals = [
            p.to_dict()
            for p in AutoReplenishmentProposal.query
            .filter_by(profile_id=profile.id)
            .order_by(AutoReplenishmentProposal.created_at.desc())
            .all()
        ]
        urgency = evaluate_replenishment_urgency(
            current_on_hand=profile.current_on_hand,
            safety_stock_units=profile.safety_stock_units,
            reorder_point_units=profile.reorder_point_units,
            eoq_units=profile.eoq_units,
            avg_daily_demand=profile.avg_daily_demand,
            lead_time_days=profile.lead_time_days,
            unit_cost=Decimal(profile.unit_cost),
            abc_class=profile.abc_class,
        )
        return {
            'profile': profile.to_dict(),
            'policy': get_abc_xyz_policy(profile.abc_class, profile.xyz_class),
            'replenishment_status': _serialize_replenishment_status(urgency),
            'latest_forecast_run': {
                'run_ref': latest_run.run_ref if latest_run else None,
                'months': latest_months,
            },
            'proposals': proposals,
        }

    @staticmethod
    def run_seasonal_forecast(profile_id: int, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        profile = db.session.get(SpareDemandProfile, profile_id)
        if not profile:
            raise DemandForecastError(f"SpareDemandProfile {profile_id} not found", status_code=404)

        opts = validate_forecast_request(payload or {})
        horizon = opts['horizon_months']
        projections = compute_seasonal_forecast(
            seasonal_category=profile.seasonal_category,
            avg_daily_demand=profile.avg_daily_demand,
            safety_stock_units=profile.safety_stock_units,
            lead_time_days=profile.lead_time_days,
            horizon_months=horizon,
        )

        run_ref = _gen_ref('DFR')
        created_rows: List[DemandForecastRun] = []
        for item in projections:
            row = DemandForecastRun(
                run_ref=run_ref,
                profile_id=profile.id,
                forecast_month_num=item['forecast_month_num'],
                projected_monthly_units=item['projected_monthly_units'],
                seasonal_index=item['seasonal_index'],
                demand_intensity=item['demand_intensity'],
                recommended_stock_cover_days=item['recommended_stock_cover_days'],
            )
            db.session.add(row)
            created_rows.append(row)

        db.session.commit()

        peak_months = [m['forecast_month_num'] for m in projections if m['demand_intensity'] == 'PEAK_SURGE']
        total_projected = sum(m['projected_monthly_units'] for m in projections)

        return {
            'run_ref': run_ref,
            'profile': profile.to_dict(),
            'horizon_months': horizon,
            'total_projected_units': total_projected,
            'peak_surge_months': peak_months,
            'months': [r.to_dict() for r in created_rows],
        }

    @staticmethod
    def list_profile_forecasts(profile_id: int, run_ref: Optional[str] = None) -> Dict[str, Any]:
        profile = db.session.get(SpareDemandProfile, profile_id)
        if not profile:
            raise DemandForecastError(f"SpareDemandProfile {profile_id} not found", status_code=404)

        query = DemandForecastRun.query.filter_by(profile_id=profile.id)
        if run_ref:
            query = query.filter_by(run_ref=run_ref.strip().upper())
        rows = query.order_by(
            DemandForecastRun.created_at.desc(),
            DemandForecastRun.forecast_month_num.asc(),
        ).all()
        return {
            'profile_id': profile.id,
            'sku': profile.sku,
            'runs': [r.to_dict() for r in rows],
            'count': len(rows),
        }

    @staticmethod
    def get_abc_xyz_matrix(warehouse_code: Optional[str] = None) -> Dict[str, Any]:
        query = SpareDemandProfile.query.filter_by(active=True)
        if warehouse_code:
            query = query.filter_by(warehouse_code=warehouse_code.strip().upper())
        profiles = query.all()

        cells: Dict[str, Dict[str, Any]] = {}
        for abc in ABC_CLASSES:
            for xyz in XYZ_CLASSES:
                code = f"{abc}{xyz}"
                cells[code] = {
                    'segment': code,
                    'abc_class': abc,
                    'xyz_class': xyz,
                    'sku_count': 0,
                    'below_rop_count': 0,
                    'annual_usage_value': 0.0,
                    'total_eoq_units': 0,
                    'policy': get_abc_xyz_policy(abc, xyz),
                }

        total_annual_value = Decimal('0.00')
        below_rop_total = 0
        for p in profiles:
            code = f"{p.abc_class}{p.xyz_class}"
            cell = cells[code]
            cell['sku_count'] += 1
            if p.current_on_hand <= p.reorder_point_units:
                cell['below_rop_count'] += 1
                below_rop_total += 1
            val = Decimal(p.annual_usage_value)
            total_annual_value += val
            cell['annual_usage_value'] = round(cell['annual_usage_value'] + float(val), 2)
            cell['total_eoq_units'] += int(p.eoq_units)

        pareto_preview = classify_abc_portfolio([(p.id, Decimal(p.annual_usage_value)) for p in profiles])

        return {
            'total_active_skus': len(profiles),
            'below_rop_skus': below_rop_total,
            'total_annual_usage_value': float(total_annual_value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
            'matrix': list(cells.values()),
            'pareto_preview_by_profile_id': pareto_preview,
        }

    @staticmethod
    def reclassify_abc_portfolio() -> Dict[str, Any]:
        profiles = SpareDemandProfile.query.filter_by(active=True).all()
        if not profiles:
            return {'total_profiles': 0, 'updated_count': 0, 'distribution': {'A': 0, 'B': 0, 'C': 0}}

        new_classes = classify_abc_portfolio([(p.id, Decimal(p.annual_usage_value)) for p in profiles])
        updated_count = 0
        distribution = {'A': 0, 'B': 0, 'C': 0}

        for p in profiles:
            new_cls = new_classes.get(p.id, 'C')
            if p.abc_class != new_cls:
                p.abc_class = new_cls
                updated_count += 1
            distribution[new_cls] += 1

        db.session.commit()
        return {
            'total_profiles': len(profiles),
            'updated_count': updated_count,
            'distribution': distribution,
        }

    @staticmethod
    def scan_replenishment(*, profile_id: Optional[int] = None, include_planned: bool = False) -> Dict[str, Any]:
        if profile_id is not None:
            profile = db.session.get(SpareDemandProfile, profile_id)
            if not profile:
                raise DemandForecastError(f"SpareDemandProfile {profile_id} not found", status_code=404)
            profiles = [profile] if profile.active else []
        else:
            profiles = SpareDemandProfile.query.filter_by(active=True).order_by(SpareDemandProfile.id.asc()).all()

        created_proposals: List[Dict[str, Any]] = []
        skipped_existing = 0

        for p in profiles:
            planned_threshold = int(round(p.reorder_point_units * 1.25))
            qualifies = p.current_on_hand <= p.reorder_point_units or (
                include_planned and p.current_on_hand <= planned_threshold
            )
            if not qualifies:
                continue

            existing_open = AutoReplenishmentProposal.query.filter_by(
                profile_id=p.id,
                status='PENDING_APPROVAL',
            ).first()
            if existing_open:
                skipped_existing += 1
                continue

            eval_res = evaluate_replenishment_urgency(
                current_on_hand=p.current_on_hand,
                safety_stock_units=p.safety_stock_units,
                reorder_point_units=p.reorder_point_units,
                eoq_units=p.eoq_units,
                avg_daily_demand=p.avg_daily_demand,
                lead_time_days=p.lead_time_days,
                unit_cost=Decimal(p.unit_cost),
                abc_class=p.abc_class,
            )

            proposal = AutoReplenishmentProposal(
                proposal_ref=_gen_ref('RPL'),
                profile_id=p.id,
                current_stock_at_trigger=p.current_on_hand,
                reorder_point=p.reorder_point_units,
                proposed_qty=eval_res['proposed_qty'],
                estimated_order_value=eval_res['estimated_order_value'],
                urgency=eval_res['urgency'],
                status='PENDING_APPROVAL',
            )
            db.session.add(proposal)
            db.session.flush()
            row = proposal.to_dict()
            row['urgency_score'] = eval_res['urgency_score']
            row['days_of_cover'] = eval_res['days_of_cover']
            created_proposals.append(row)

        db.session.commit()
        return {
            'evaluated_count': len(profiles),
            'created_count': len(created_proposals),
            'skipped_existing_count': skipped_existing,
            'created_proposals': created_proposals,
        }

    @staticmethod
    def list_proposals(
        *,
        status: Optional[str] = None,
        urgency: Optional[str] = None,
        profile_id: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        query = AutoReplenishmentProposal.query
        if status:
            st = status.strip().upper()
            if st not in PROPOSAL_STATUSES:
                raise DemandForecastError(f"status must be one of {PROPOSAL_STATUSES}")
            query = query.filter_by(status=st)
        if urgency:
            urg = urgency.strip().upper()
            if urg not in URGENCY_LEVELS:
                raise DemandForecastError(f"urgency must be one of {URGENCY_LEVELS}")
            query = query.filter_by(urgency=urg)
        if profile_id is not None:
            query = query.filter_by(profile_id=profile_id)

        urgency_rank = {'CRITICAL_STOCKOUT_RISK': 0, 'REORDER_NOW': 1, 'PLANNED': 2}
        rows = query.order_by(AutoReplenishmentProposal.created_at.desc()).all()
        rows.sort(key=lambda r: urgency_rank.get(r.urgency, 9))
        return [r.to_dict() for r in rows]

    @staticmethod
    def review_proposal(proposal_id: int, payload: Dict[str, Any], *, actor_user_id: int) -> Dict[str, Any]:
        proposal = db.session.get(AutoReplenishmentProposal, proposal_id)
        if not proposal:
            raise DemandForecastError(f"AutoReplenishmentProposal {proposal_id} not found", status_code=404)

        if proposal.status != 'PENDING_APPROVAL':
            raise DemandForecastError(
                f"Proposal {proposal.proposal_ref} already reviewed with status '{proposal.status}'",
                status_code=409,
            )

        new_status = validate_proposal_decision(payload)
        proposal.status = new_status
        proposal.approved_by_user_id = actor_user_id
        proposal.reviewed_at = _utcnow()
        db.session.commit()
        return proposal.to_dict()
