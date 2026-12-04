"""
FIXCONNECT - Business Intelligence Cohort Retention, Margin Waterfalls & Unit Economics Service
Orchestrates cohort LTV/CAC snapshots, multi-offset retention curves, category margin waterfalls,
technician unit economics payback, executive summaries, and CSV exports.
"""

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import uuid

from backend.extensions import db
from backend.models import User
from backend.domains.bi_cohorts.cohort_engine import (
    ZERO,
    ZERO_CAC_CAPPED_RATIO,
    build_retention_curve,
    calculate_cohort_metrics,
    calculate_technician_unit_economics,
    compute_margin_waterfall,
    export_cohorts_csv,
    export_waterfalls_csv,
    grade_unit_economics,
)
from backend.domains.bi_cohorts.models import (
    ACQUISITION_CHANNELS,
    APPLIANCE_CATEGORIES,
    CategoryMarginWaterfall,
    CustomerCohortSnapshot,
    HEALTH_GRADES,
    TechnicianUnitEconomics,
)
from backend.domains.bi_cohorts.validators import (
    BiConflictError,
    BiNotFoundError,
    BiValidationError,
    validate_cohort_snapshot_payload,
    validate_enum,
    validate_month,
    validate_tech_econ_payload,
    validate_waterfall_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _q(val: Decimal) -> Decimal:
    return val.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def _require_technician_user(technician_id: int) -> User:
    user = db.session.get(User, technician_id)
    if not user or (user.role or '').upper() != 'TECHNICIAN':
        raise BiNotFoundError(f"Technician user {technician_id} not found.")
    return user


class BiCohortsService:
    """Orchestration service for BI cohort analytics, category margin waterfalls, and tech unit economics."""

    # ------------------------------------------------------------------
    # Customer Cohort Snapshots & Retention Curves
    # ------------------------------------------------------------------
    @staticmethod
    def record_cohort_snapshot(payload: dict) -> dict:
        data = validate_cohort_snapshot_payload(payload)
        metrics = calculate_cohort_metrics(
            initial_customers=data['initial_customers'],
            retained_customers=data['retained_customers'],
            month_offset=data['month_offset'],
            cumulative_revenue_inr=data['cumulative_revenue_inr'],
            acquisition_spend_inr=data['acquisition_spend_inr'],
            gross_margin_pct=data['gross_margin_pct'],
        )

        existing = CustomerCohortSnapshot.query.filter_by(
            cohort_month=data['cohort_month'],
            acquisition_channel=data['acquisition_channel'],
            month_offset=data['month_offset'],
        ).first()

        if existing and not data['upsert']:
            raise BiConflictError(
                f"Cohort snapshot already exists for {data['cohort_month']} / "
                f"{data['acquisition_channel']} / M{data['month_offset']}."
            )

        if data['snapshot_ref']:
            ref_owner = CustomerCohortSnapshot.query.filter_by(snapshot_ref=data['snapshot_ref']).first()
            if ref_owner and (not existing or ref_owner.id != existing.id):
                raise BiConflictError(f"snapshot_ref '{data['snapshot_ref']}' is already in use.")

        if existing:
            if data['snapshot_ref']:
                existing.snapshot_ref = data['snapshot_ref']
            existing.initial_customers = data['initial_customers']
            existing.retained_customers = data['retained_customers']
            existing.retention_rate_pct = metrics['retention_rate_pct']
            existing.cumulative_revenue_inr = data['cumulative_revenue_inr']
            existing.acquisition_spend_inr = data['acquisition_spend_inr']
            existing.computed_ltv_inr = metrics['computed_ltv_inr']
            existing.computed_cac_inr = metrics['computed_cac_inr']
            existing.ltv_cac_ratio = metrics['ltv_cac_ratio']
            existing.computed_at = _utcnow()
            snapshot = existing
            action = 'updated'
        else:
            ref = data['snapshot_ref'] or (
                f"COH-{data['cohort_month'].replace('-', '')}-"
                f"{data['acquisition_channel'][:4]}-M{data['month_offset']:02d}-"
                f"{uuid.uuid4().hex[:4].upper()}"
            )
            snapshot = CustomerCohortSnapshot(
                snapshot_ref=ref,
                cohort_month=data['cohort_month'],
                acquisition_channel=data['acquisition_channel'],
                initial_customers=data['initial_customers'],
                month_offset=data['month_offset'],
                retained_customers=data['retained_customers'],
                retention_rate_pct=metrics['retention_rate_pct'],
                cumulative_revenue_inr=data['cumulative_revenue_inr'],
                acquisition_spend_inr=data['acquisition_spend_inr'],
                computed_ltv_inr=metrics['computed_ltv_inr'],
                computed_cac_inr=metrics['computed_cac_inr'],
                ltv_cac_ratio=metrics['ltv_cac_ratio'],
            )
            db.session.add(snapshot)
            action = 'created'

        db.session.commit()
        return {
            'action': action,
            'snapshot': snapshot.to_dict(),
            'metrics': {
                'health_grade': metrics['health_grade'],
                'arpu_retained_inr': float(metrics['arpu_retained_inr']),
                'cac_payback_achieved': metrics['cac_payback_achieved'],
            },
        }

    @staticmethod
    def list_cohort_snapshots(
        cohort_month: str | None = None,
        acquisition_channel: str | None = None,
        health_grade: str | None = None,
    ) -> list[dict]:
        query = CustomerCohortSnapshot.query
        if cohort_month:
            query = query.filter_by(cohort_month=validate_month(cohort_month, 'cohort_month'))
        if acquisition_channel:
            ch = validate_enum(acquisition_channel, ACQUISITION_CHANNELS, 'acquisition_channel')
            query = query.filter_by(acquisition_channel=ch)

        rows = query.order_by(
            CustomerCohortSnapshot.cohort_month.desc(),
            CustomerCohortSnapshot.acquisition_channel.asc(),
            CustomerCohortSnapshot.month_offset.asc(),
        ).all()
        dicts = [r.to_dict() for r in rows]

        if health_grade:
            grade = validate_enum(health_grade, HEALTH_GRADES, 'health_grade')
            dicts = [d for d in dicts if d['health_grade'] == grade]
        return dicts

    @staticmethod
    def get_cohort_snapshot(snapshot_id: int) -> dict:
        row = db.session.get(CustomerCohortSnapshot, snapshot_id)
        if not row:
            raise BiNotFoundError(f"Cohort snapshot {snapshot_id} not found.")
        return row.to_dict()

    @staticmethod
    def delete_cohort_snapshot(snapshot_id: int) -> dict:
        row = db.session.get(CustomerCohortSnapshot, snapshot_id)
        if not row:
            raise BiNotFoundError(f"Cohort snapshot {snapshot_id} not found.")
        deleted_ref = row.snapshot_ref
        db.session.delete(row)
        db.session.commit()
        return {'deleted_id': snapshot_id, 'snapshot_ref': deleted_ref}

    @staticmethod
    def get_retention_curve(
        cohort_month: str,
        acquisition_channel: str | None = None,
    ) -> dict:
        month = validate_month(cohort_month, 'cohort_month')
        query = CustomerCohortSnapshot.query.filter_by(cohort_month=month)

        if acquisition_channel:
            ch = validate_enum(acquisition_channel, ACQUISITION_CHANNELS, 'acquisition_channel')
            snaps = query.filter_by(acquisition_channel=ch).order_by(
                CustomerCohortSnapshot.month_offset.asc()
            ).all()
            curve = build_retention_curve(snaps)
            return {
                'cohort_month': month,
                'acquisition_channel': ch,
                'curve': curve,
            }

        all_snaps = query.order_by(
            CustomerCohortSnapshot.acquisition_channel.asc(),
            CustomerCohortSnapshot.month_offset.asc(),
        ).all()

        by_channel = {}
        for snap in all_snaps:
            by_channel.setdefault(snap.acquisition_channel, []).append(snap)

        channel_curves = {
            ch: build_retention_curve(ch_snaps)
            for ch, ch_snaps in sorted(by_channel.items())
        }
        return {
            'cohort_month': month,
            'acquisition_channel': None,
            'channels': channel_curves,
            'channel_count': len(channel_curves),
        }

    @staticmethod
    def get_channel_ltv_cac_summary(cohort_month: str | None = None) -> dict:
        query = CustomerCohortSnapshot.query
        if cohort_month:
            query = query.filter_by(cohort_month=validate_month(cohort_month, 'cohort_month'))
        rows = query.order_by(
            CustomerCohortSnapshot.cohort_month.asc(),
            CustomerCohortSnapshot.acquisition_channel.asc(),
            CustomerCohortSnapshot.month_offset.asc(),
        ).all()

        # Take latest month_offset snapshot per (cohort_month, acquisition_channel)
        latest_per_cohort = {}
        for snap in rows:
            key = (snap.cohort_month, snap.acquisition_channel)
            prev = latest_per_cohort.get(key)
            if prev is None or snap.month_offset >= prev.month_offset:
                latest_per_cohort[key] = snap

        channel_acc = {}
        for snap in latest_per_cohort.values():
            ch = snap.acquisition_channel
            bucket = channel_acc.setdefault(ch, {
                'acquisition_channel': ch,
                'cohort_count': 0,
                'initial_customers': 0,
                'latest_retained_customers': 0,
                'cumulative_revenue_inr': ZERO,
                'acquisition_spend_inr': ZERO,
            })
            bucket['cohort_count'] += 1
            bucket['initial_customers'] += snap.initial_customers
            bucket['latest_retained_customers'] += snap.retained_customers
            bucket['cumulative_revenue_inr'] += Decimal(str(snap.cumulative_revenue_inr or '0.00'))
            bucket['acquisition_spend_inr'] += Decimal(str(snap.acquisition_spend_inr or '0.00'))

        channels = []
        for ch, b in sorted(channel_acc.items()):
            init_c = b['initial_customers']
            ret_c = b['latest_retained_customers']
            rev = _q(b['cumulative_revenue_inr'])
            spend = _q(b['acquisition_spend_inr'])

            blended_ltv = _q(rev / Decimal(init_c)) if init_c > 0 else ZERO
            blended_cac = _q(spend / Decimal(init_c)) if init_c > 0 else ZERO
            if blended_cac > ZERO:
                ratio = float(_q(blended_ltv / blended_cac))
            elif blended_ltv > ZERO:
                ratio = ZERO_CAC_CAPPED_RATIO
            else:
                ratio = 0.0

            ret_pct = float(_q((Decimal(ret_c) / Decimal(init_c)) * Decimal('100'))) if init_c > 0 else 0.0
            channels.append({
                'acquisition_channel': ch,
                'cohort_count': b['cohort_count'],
                'initial_customers': init_c,
                'latest_retained_customers': ret_c,
                'weighted_retention_pct': ret_pct,
                'total_cumulative_revenue_inr': float(rev),
                'total_acquisition_spend_inr': float(spend),
                'blended_ltv_inr': float(blended_ltv),
                'blended_cac_inr': float(blended_cac),
                'ltv_cac_ratio': ratio,
                'health_grade': grade_unit_economics(ratio),
            })

        return {
            'cohort_month': cohort_month,
            'channels': channels,
            'count': len(channels),
        }

    # ------------------------------------------------------------------
    # Category Margin Waterfalls
    # ------------------------------------------------------------------
    @staticmethod
    def record_margin_waterfall(payload: dict) -> dict:
        data = validate_waterfall_payload(payload)
        wf_calc = compute_margin_waterfall(
            gross_billed_inr=data['gross_billed_inr'],
            discounts_refunds_inr=data['discounts_refunds_inr'],
            parts_cogs_inr=data['parts_cogs_inr'],
            tech_payout_inr=data['tech_payout_inr'],
            warranty_reserve_inr=data['warranty_reserve_inr'],
            gateway_fees_inr=data['gateway_fees_inr'],
        )

        existing = CategoryMarginWaterfall.query.filter_by(
            period_month=data['period_month'],
            appliance_category=data['appliance_category'],
        ).first()

        if existing and not data['upsert']:
            raise BiConflictError(
                f"Margin waterfall already recorded for {data['period_month']} / {data['appliance_category']}."
            )

        if data['waterfall_ref']:
            ref_owner = CategoryMarginWaterfall.query.filter_by(waterfall_ref=data['waterfall_ref']).first()
            if ref_owner and (not existing or ref_owner.id != existing.id):
                raise BiConflictError(f"waterfall_ref '{data['waterfall_ref']}' is already in use.")

        if existing:
            if data['waterfall_ref']:
                existing.waterfall_ref = data['waterfall_ref']
            existing.gross_billed_inr = wf_calc['gross_billed_inr']
            existing.discounts_refunds_inr = wf_calc['discounts_refunds_inr']
            existing.net_revenue_inr = wf_calc['net_revenue_inr']
            existing.parts_cogs_inr = wf_calc['parts_cogs_inr']
            existing.tech_payout_inr = wf_calc['tech_payout_inr']
            existing.warranty_reserve_inr = wf_calc['warranty_reserve_inr']
            existing.gateway_fees_inr = wf_calc['gateway_fees_inr']
            existing.contribution_margin_inr = wf_calc['contribution_margin_inr']
            existing.contribution_margin_pct = wf_calc['contribution_margin_pct']
            existing.recorded_at = _utcnow()
            waterfall = existing
            action = 'updated'
        else:
            ref = data['waterfall_ref'] or (
                f"WF-{data['period_month'].replace('-', '')}-"
                f"{data['appliance_category'][:4]}-{uuid.uuid4().hex[:4].upper()}"
            )
            waterfall = CategoryMarginWaterfall(
                waterfall_ref=ref,
                period_month=data['period_month'],
                appliance_category=data['appliance_category'],
                gross_billed_inr=wf_calc['gross_billed_inr'],
                discounts_refunds_inr=wf_calc['discounts_refunds_inr'],
                net_revenue_inr=wf_calc['net_revenue_inr'],
                parts_cogs_inr=wf_calc['parts_cogs_inr'],
                tech_payout_inr=wf_calc['tech_payout_inr'],
                warranty_reserve_inr=wf_calc['warranty_reserve_inr'],
                gateway_fees_inr=wf_calc['gateway_fees_inr'],
                contribution_margin_inr=wf_calc['contribution_margin_inr'],
                contribution_margin_pct=wf_calc['contribution_margin_pct'],
            )
            db.session.add(waterfall)
            action = 'created'

        db.session.commit()
        return {
            'action': action,
            'waterfall': waterfall.to_dict(),
            'steps': wf_calc['steps'],
        }

    @staticmethod
    def list_margin_waterfalls(
        period_month: str | None = None,
        appliance_category: str | None = None,
    ) -> dict:
        query = CategoryMarginWaterfall.query
        if period_month:
            query = query.filter_by(period_month=validate_month(period_month, 'period_month'))
        if appliance_category:
            cat = validate_enum(appliance_category, APPLIANCE_CATEGORIES, 'appliance_category')
            query = query.filter_by(appliance_category=cat)

        rows = query.order_by(
            CategoryMarginWaterfall.period_month.desc(),
            CategoryMarginWaterfall.contribution_margin_pct.desc(),
        ).all()

        total_gross = sum((Decimal(str(r.gross_billed_inr or 0)) for r in rows), ZERO)
        total_discounts = sum((Decimal(str(r.discounts_refunds_inr or 0)) for r in rows), ZERO)
        total_cogs = sum((Decimal(str(r.parts_cogs_inr or 0)) for r in rows), ZERO)
        total_payout = sum((Decimal(str(r.tech_payout_inr or 0)) for r in rows), ZERO)
        total_warranty = sum((Decimal(str(r.warranty_reserve_inr or 0)) for r in rows), ZERO)
        total_gateway = sum((Decimal(str(r.gateway_fees_inr or 0)) for r in rows), ZERO)

        portfolio_calc = compute_margin_waterfall(
            gross_billed_inr=total_gross,
            discounts_refunds_inr=total_discounts,
            parts_cogs_inr=total_cogs,
            tech_payout_inr=total_payout,
            warranty_reserve_inr=total_warranty,
            gateway_fees_inr=total_gateway,
        )

        return {
            'waterfalls': [r.to_dict() for r in rows],
            'count': len(rows),
            'portfolio_summary': {
                'gross_billed_inr': float(portfolio_calc['gross_billed_inr']),
                'discounts_refunds_inr': float(portfolio_calc['discounts_refunds_inr']),
                'net_revenue_inr': float(portfolio_calc['net_revenue_inr']),
                'parts_cogs_inr': float(portfolio_calc['parts_cogs_inr']),
                'tech_payout_inr': float(portfolio_calc['tech_payout_inr']),
                'warranty_reserve_inr': float(portfolio_calc['warranty_reserve_inr']),
                'gateway_fees_inr': float(portfolio_calc['gateway_fees_inr']),
                'contribution_margin_inr': float(portfolio_calc['contribution_margin_inr']),
                'contribution_margin_pct': portfolio_calc['contribution_margin_pct'],
                'steps': portfolio_calc['steps'],
            },
        }

    @staticmethod
    def get_margin_waterfall(waterfall_id: int) -> dict:
        row = db.session.get(CategoryMarginWaterfall, waterfall_id)
        if not row:
            raise BiNotFoundError(f"Category margin waterfall {waterfall_id} not found.")
        wf_calc = compute_margin_waterfall(
            gross_billed_inr=Decimal(str(row.gross_billed_inr)),
            discounts_refunds_inr=Decimal(str(row.discounts_refunds_inr)),
            parts_cogs_inr=Decimal(str(row.parts_cogs_inr)),
            tech_payout_inr=Decimal(str(row.tech_payout_inr)),
            warranty_reserve_inr=Decimal(str(row.warranty_reserve_inr)),
            gateway_fees_inr=Decimal(str(row.gateway_fees_inr)),
        )
        return {
            'waterfall': row.to_dict(),
            'steps': wf_calc['steps'],
        }

    # ------------------------------------------------------------------
    # Technician Unit Economics & Payback
    # ------------------------------------------------------------------
    @staticmethod
    def record_tech_unit_economics(payload: dict) -> dict:
        data = validate_tech_econ_payload(payload)
        _require_technician_user(data['technician_id'])

        metrics = calculate_technician_unit_economics(
            jobs_completed=data['jobs_completed'],
            gross_revenue_inr=data['gross_revenue_inr'],
            incentive_payout_inr=data['incentive_payout_inr'],
            rework_cost_inr=data['rework_cost_inr'],
            onboarding_cac_inr=data['onboarding_cac_inr'],
        )

        existing = TechnicianUnitEconomics.query.filter_by(
            technician_id=data['technician_id'],
            period_month=data['period_month'],
        ).first()

        if existing and not data['upsert']:
            raise BiConflictError(
                f"Unit economics already recorded for technician {data['technician_id']} in {data['period_month']}."
            )

        if data['econ_ref']:
            ref_owner = TechnicianUnitEconomics.query.filter_by(econ_ref=data['econ_ref']).first()
            if ref_owner and (not existing or ref_owner.id != existing.id):
                raise BiConflictError(f"econ_ref '{data['econ_ref']}' is already in use.")

        if existing:
            if data['econ_ref']:
                existing.econ_ref = data['econ_ref']
            existing.jobs_completed = data['jobs_completed']
            existing.gross_revenue_inr = data['gross_revenue_inr']
            existing.incentive_payout_inr = data['incentive_payout_inr']
            existing.rework_cost_inr = data['rework_cost_inr']
            existing.net_margin_per_job_inr = metrics['net_margin_per_job_inr']
            existing.onboarding_cac_inr = data['onboarding_cac_inr']
            existing.payback_months = metrics['payback_months']
            existing.computed_at = _utcnow()
            record = existing
            action = 'updated'
        else:
            ref = data['econ_ref'] or (
                f"ECON-{data['period_month'].replace('-', '')}-"
                f"T{data['technician_id']}-{uuid.uuid4().hex[:4].upper()}"
            )
            record = TechnicianUnitEconomics(
                econ_ref=ref,
                technician_id=data['technician_id'],
                period_month=data['period_month'],
                jobs_completed=data['jobs_completed'],
                gross_revenue_inr=data['gross_revenue_inr'],
                incentive_payout_inr=data['incentive_payout_inr'],
                rework_cost_inr=data['rework_cost_inr'],
                net_margin_per_job_inr=metrics['net_margin_per_job_inr'],
                onboarding_cac_inr=data['onboarding_cac_inr'],
                payback_months=metrics['payback_months'],
            )
            db.session.add(record)
            action = 'created'

        db.session.commit()
        return {
            'action': action,
            'unit_economics': record.to_dict(),
            'metrics': {
                'monthly_net_margin_inr': float(metrics['monthly_net_margin_inr']),
                'gross_revenue_per_job_inr': float(metrics['gross_revenue_per_job_inr']),
                'payback_status': metrics['payback_status'],
                'rework_cost_pct_of_revenue': metrics['rework_cost_pct_of_revenue'],
            },
        }

    @staticmethod
    def list_tech_unit_economics(
        period_month: str | None = None,
        technician_id: int | None = None,
    ) -> dict:
        query = TechnicianUnitEconomics.query
        if period_month:
            query = query.filter_by(period_month=validate_month(period_month, 'period_month'))
        if technician_id is not None:
            query = query.filter_by(technician_id=int(technician_id))

        rows = query.order_by(
            TechnicianUnitEconomics.period_month.desc(),
            TechnicianUnitEconomics.net_margin_per_job_inr.desc(),
        ).all()

        dicts = []
        for row in rows:
            item = row.to_dict()
            metrics = calculate_technician_unit_economics(
                jobs_completed=row.jobs_completed,
                gross_revenue_inr=Decimal(str(row.gross_revenue_inr)),
                incentive_payout_inr=Decimal(str(row.incentive_payout_inr)),
                rework_cost_inr=Decimal(str(row.rework_cost_inr)),
                onboarding_cac_inr=Decimal(str(row.onboarding_cac_inr)),
            )
            item['payback_status'] = metrics['payback_status']
            item['monthly_net_margin_inr'] = float(metrics['monthly_net_margin_inr'])
            dicts.append(item)

        avg_margin = round(sum(d['net_margin_per_job_inr'] for d in dicts) / len(dicts), 2) if dicts else 0.0
        recoverable = [d['payback_months'] for d in dicts if d['payback_status'] != 'UNRECOVERABLE']
        avg_payback = round(sum(recoverable) / len(recoverable), 2) if recoverable else 0.0

        return {
            'records': dicts,
            'count': len(dicts),
            'summary': {
                'avg_net_margin_per_job_inr': avg_margin,
                'avg_payback_months': avg_payback,
                'total_jobs_completed': sum(d['jobs_completed'] for d in dicts),
            },
        }

    @staticmethod
    def get_tech_unit_economics(econ_id: int) -> dict:
        row = db.session.get(TechnicianUnitEconomics, econ_id)
        if not row:
            raise BiNotFoundError(f"Technician unit economics record {econ_id} not found.")
        metrics = calculate_technician_unit_economics(
            jobs_completed=row.jobs_completed,
            gross_revenue_inr=Decimal(str(row.gross_revenue_inr)),
            incentive_payout_inr=Decimal(str(row.incentive_payout_inr)),
            rework_cost_inr=Decimal(str(row.rework_cost_inr)),
            onboarding_cac_inr=Decimal(str(row.onboarding_cac_inr)),
        )
        return {
            'unit_economics': row.to_dict(),
            'metrics': {
                'monthly_net_margin_inr': float(metrics['monthly_net_margin_inr']),
                'gross_revenue_per_job_inr': float(metrics['gross_revenue_per_job_inr']),
                'payback_status': metrics['payback_status'],
                'rework_cost_pct_of_revenue': metrics['rework_cost_pct_of_revenue'],
            },
        }

    # ------------------------------------------------------------------
    # Executive Overview & CSV Exports
    # ------------------------------------------------------------------
    @staticmethod
    def get_executive_overview(period_month: str | None = None) -> dict:
        cohort_rows = BiCohortsService.list_cohort_snapshots(cohort_month=period_month)
        grade_counts = {g: 0 for g in HEALTH_GRADES}
        for c in cohort_rows:
            grade_counts[c['health_grade']] = grade_counts.get(c['health_grade'], 0) + 1

        avg_ltv_cac = (
            round(sum(c['ltv_cac_ratio'] for c in cohort_rows) / len(cohort_rows), 2)
            if cohort_rows
            else 0.0
        )

        wf_data = BiCohortsService.list_margin_waterfalls(period_month=period_month)
        tech_data = BiCohortsService.list_tech_unit_economics(period_month=period_month)

        return {
            'period_month': period_month,
            'cohorts': {
                'snapshot_count': len(cohort_rows),
                'avg_ltv_cac_ratio': avg_ltv_cac,
                'overall_health_grade': grade_unit_economics(avg_ltv_cac) if cohort_rows else 'SUBOPTIMAL',
                'grade_counts': grade_counts,
            },
            'waterfalls': wf_data['portfolio_summary'],
            'tech_economics': {
                'record_count': tech_data['count'],
                **tech_data['summary'],
            },
        }

    @staticmethod
    def export_dataset_csv(
        dataset: str,
        month: str | None = None,
        acquisition_channel: str | None = None,
    ) -> tuple[str, str]:
        kind = (dataset or 'cohorts').strip().lower()
        if kind == 'cohorts':
            rows = BiCohortsService.list_cohort_snapshots(
                cohort_month=month,
                acquisition_channel=acquisition_channel,
            )
            return export_cohorts_csv(rows), 'bi_customer_cohorts.csv'
        if kind == 'waterfalls':
            wf_data = BiCohortsService.list_margin_waterfalls(period_month=month)
            return export_waterfalls_csv(wf_data['waterfalls']), 'bi_margin_waterfalls.csv'
        raise BiValidationError("dataset must be 'cohorts' or 'waterfalls'.")
