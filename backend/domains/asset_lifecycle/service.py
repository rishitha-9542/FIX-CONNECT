"""
FIXCONNECT - Asset Lifecycle Service Layer
"""

import csv
import io
from datetime import date, datetime, timedelta, timezone
import uuid

from backend.extensions import db
from backend.domains.asset_lifecycle.models import (
    HouseholdApplianceAsset,
    ApplianceErrorTelemetry,
    PredictivePmSchedule,
    RepairReplaceEvaluation,
)
from backend.domains.asset_lifecycle.validators import (
    ALLOWED_ASSET_STATUSES,
    ALLOWED_PM_STATUSES,
    AssetAccessDeniedError,
    AssetNotFoundError,
    AssetValidationError,
    validate_asset_payload,
    validate_pm_payload,
    validate_positive_amount,
    validate_telemetry_payload,
)
from backend.domains.asset_lifecycle.depreciation_engine import (
    DEFAULT_INTERVAL_DAYS,
    compute_declining_book_value,
    compute_updated_health_score,
    decode_error_code,
    evaluate_repair_vs_replace,
)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"


class AssetLifecycleService:

    @staticmethod
    def _get_authorized_asset(asset_id: int, actor_customer_id: int | None, is_admin: bool = False) -> HouseholdApplianceAsset:
        asset = db.session.get(HouseholdApplianceAsset, int(asset_id))
        if not asset:
            raise AssetNotFoundError(f"Appliance asset #{asset_id} not found")
        if not is_admin and asset.customer_id != actor_customer_id:
            raise AssetAccessDeniedError("Access forbidden: appliance does not belong to this customer account")
        return asset

    @staticmethod
    def register_asset(customer_id: int, payload: dict) -> dict:
        clean = validate_asset_payload(payload)
        asset = HouseholdApplianceAsset(
            asset_code=_gen_ref('AST'),
            customer_id=customer_id,
            category=clean['category'],
            brand=clean['brand'],
            model_number=clean['model_number'],
            serial_number=clean['serial_number'],
            purchase_date=clean['purchase_date'],
            purchase_price_inr=clean['purchase_price_inr'],
            expected_lifespan_years=clean['expected_lifespan_years'],
            annual_kwh_baseline=clean['annual_kwh_baseline'],
            health_score=96,
            status='ACTIVE',
            notes=clean['notes'],
        )
        db.session.add(asset)
        db.session.flush()

        # Provision initial baseline predictive maintenance task
        interval = DEFAULT_INTERVAL_DAYS.get(clean['category'], 180)
        due_date = (date.today() + timedelta(days=interval)).isoformat()
        pm = PredictivePmSchedule(
            schedule_ref=_gen_ref('PM'),
            asset_id=asset.id,
            customer_id=customer_id,
            task_title=f"Routine {clean['category'].replace('_', ' ').title()} Preventive Inspection",
            interval_days=interval,
            next_due_date=due_date,
            priority='ROUTINE',
            status='SCHEDULED',
            estimated_cost_inr=499.0,
        )
        db.session.add(pm)
        db.session.commit()

        result = asset.to_dict()
        result['depreciation'] = compute_declining_book_value(
            float(asset.purchase_price_inr),
            asset.purchase_date,
            asset.expected_lifespan_years,
        )
        result['initial_pm'] = pm.to_dict()
        return result

    @staticmethod
    def list_assets(customer_id: int | None = None, category: str | None = None, status: str | None = None) -> list[dict]:
        query = HouseholdApplianceAsset.query
        if customer_id is not None:
            query = query.filter_by(customer_id=customer_id)
        if category:
            query = query.filter_by(category=category.strip().upper())
        if status:
            query = query.filter_by(status=status.strip().upper())

        assets = query.order_by(HouseholdApplianceAsset.id.desc()).all()
        enriched = []
        for asset in assets:
            item = asset.to_dict()
            item['depreciation'] = compute_declining_book_value(
                float(asset.purchase_price_inr),
                asset.purchase_date,
                asset.expected_lifespan_years,
            )
            enriched.append(item)
        return enriched

    @staticmethod
    def update_asset_status(asset_id: int, new_status: str, actor_customer_id: int | None, is_admin: bool = False) -> dict:
        asset = AssetLifecycleService._get_authorized_asset(asset_id, actor_customer_id, is_admin)
        normalized = str(new_status or '').strip().upper()
        if normalized not in ALLOWED_ASSET_STATUSES:
            raise AssetValidationError(f"Invalid asset status '{new_status}'")
        asset.status = normalized
        db.session.commit()
        return asset.to_dict()

    @staticmethod
    def ingest_error_telemetry(
        asset_id: int,
        payload: dict,
        actor_customer_id: int | None,
        is_admin: bool = False,
    ) -> dict:
        asset = AssetLifecycleService._get_authorized_asset(asset_id, actor_customer_id, is_admin)
        clean = validate_telemetry_payload(payload)
        decoded = decode_error_code(
            category=asset.category,
            error_code=clean['error_code'],
            voltage_v=clean['voltage_reading_v'],
            ambient_temp_c=clean['ambient_temp_c'],
        )

        event = ApplianceErrorTelemetry(
            telemetry_ref=_gen_ref('TEL'),
            asset_id=asset.id,
            customer_id=asset.customer_id,
            error_code=clean['error_code'],
            component_subsystem=decoded['component_subsystem'],
            severity=decoded['severity'],
            diagnostic_summary=decoded['diagnostic_summary'],
            estimated_repair_cost_inr=decoded['estimated_repair_cost_inr'],
            voltage_reading_v=clean['voltage_reading_v'],
            ambient_temp_c=clean['ambient_temp_c'],
            auto_pm_triggered=decoded['auto_pm_triggered'],
        )
        db.session.add(event)

        pending_pm = PredictivePmSchedule.query.filter(
            PredictivePmSchedule.asset_id == asset.id,
            PredictivePmSchedule.status.in_(['SCHEDULED', 'DUE_SOON', 'OVERDUE']),
        ).count()
        asset.health_score = compute_updated_health_score(asset.health_score, decoded['severity'], pending_pm)

        created_pm = None
        if decoded['auto_pm_triggered']:
            asset.status = 'MAINTENANCE_DUE'
            due_offset = 2 if decoded['severity'] == 'CRITICAL' else 7
            created_pm = PredictivePmSchedule(
                schedule_ref=_gen_ref('PM'),
                asset_id=asset.id,
                customer_id=asset.customer_id,
                task_title=f"Urgent {decoded['component_subsystem'].replace('_', ' ').title()} Check ({clean['error_code']})",
                interval_days=DEFAULT_INTERVAL_DAYS.get(asset.category, 180),
                next_due_date=(date.today() + timedelta(days=due_offset)).isoformat(),
                priority='CRITICAL' if decoded['severity'] == 'CRITICAL' else 'ELEVATED',
                status='DUE_SOON',
                estimated_cost_inr=decoded['estimated_repair_cost_inr'],
            )
            db.session.add(created_pm)

        db.session.commit()
        return {
            'telemetry': event.to_dict(),
            'updated_health_score': asset.health_score,
            'asset_status': asset.status,
            'triggered_pm': created_pm.to_dict() if created_pm else None,
        }

    @staticmethod
    def list_telemetry(asset_id: int, actor_customer_id: int | None, is_admin: bool = False) -> list[dict]:
        asset = AssetLifecycleService._get_authorized_asset(asset_id, actor_customer_id, is_admin)
        rows = (
            ApplianceErrorTelemetry.query
            .filter_by(asset_id=asset.id)
            .order_by(ApplianceErrorTelemetry.id.desc())
            .all()
        )
        return [r.to_dict() for r in rows]

    @staticmethod
    def create_pm_schedule(asset_id: int, payload: dict, actor_customer_id: int | None, is_admin: bool = False) -> dict:
        asset = AssetLifecycleService._get_authorized_asset(asset_id, actor_customer_id, is_admin)
        clean = validate_pm_payload(payload)
        pm = PredictivePmSchedule(
            schedule_ref=_gen_ref('PM'),
            asset_id=asset.id,
            customer_id=asset.customer_id,
            task_title=clean['task_title'],
            interval_days=clean['interval_days'],
            next_due_date=clean['next_due_date'],
            priority=clean['priority'],
            status='SCHEDULED',
            estimated_cost_inr=clean['estimated_cost_inr'],
        )
        db.session.add(pm)
        db.session.commit()
        return pm.to_dict()

    @staticmethod
    def update_pm_status(schedule_id: int, status: str, completed_booking_id: str | None, actor_customer_id: int | None, is_admin: bool = False) -> dict:
        pm = db.session.get(PredictivePmSchedule, int(schedule_id))
        if not pm:
            raise AssetNotFoundError(f"PM schedule #{schedule_id} not found")
        if not is_admin and pm.customer_id != actor_customer_id:
            raise AssetAccessDeniedError("Access forbidden for this PM schedule")

        normalized = str(status or '').strip().upper()
        if normalized not in ALLOWED_PM_STATUSES:
            raise AssetValidationError(f"Invalid PM schedule status '{status}'")

        pm.status = normalized
        if completed_booking_id:
            pm.completed_booking_id = str(completed_booking_id).strip()[:20]
        if normalized == 'COMPLETED':
            asset = db.session.get(HouseholdApplianceAsset, pm.asset_id)
            if asset:
                asset.health_score = min(100, asset.health_score + 12)
                asset.status = 'ACTIVE'
        db.session.commit()
        return pm.to_dict()

    @staticmethod
    def list_pm_schedules(customer_id: int | None = None, status: str | None = None) -> list[dict]:
        query = PredictivePmSchedule.query
        if customer_id is not None:
            query = query.filter_by(customer_id=customer_id)
        if status:
            query = query.filter_by(status=status.strip().upper())
        return [r.to_dict() for r in query.order_by(PredictivePmSchedule.next_due_date.asc()).all()]

    @staticmethod
    def create_repair_replace_evaluation(
        asset_id: int,
        payload: dict,
        actor_customer_id: int | None,
        is_admin: bool = False,
    ) -> dict:
        asset = AssetLifecycleService._get_authorized_asset(asset_id, actor_customer_id, is_admin)
        repair_cost = validate_positive_amount(payload.get('proposed_repair_cost_inr'), 'proposed_repair_cost_inr', minimum=50.0, maximum=300000.0)
        default_repl = max(repair_cost * 2.0, float(asset.purchase_price_inr) * 1.05)
        repl_price = validate_positive_amount(
            payload.get('replacement_price_inr', default_repl),
            'replacement_price_inr',
            minimum=1000.0,
            maximum=500000.0,
        )
        tariff = validate_positive_amount(payload.get('tariff_inr_per_kwh', 7.25), 'tariff_inr_per_kwh', minimum=1.0, maximum=30.0)

        analysis = evaluate_repair_vs_replace(
            purchase_price_inr=float(asset.purchase_price_inr),
            purchase_date_iso=asset.purchase_date,
            expected_lifespan_years=asset.expected_lifespan_years,
            annual_kwh_baseline=float(asset.annual_kwh_baseline or 420.0),
            proposed_repair_cost_inr=repair_cost,
            replacement_price_inr=repl_price,
            cumulative_repair_spend_inr=float(asset.cumulative_repair_spend_inr or 0.0),
            tariff_inr_per_kwh=tariff,
        )

        ev = RepairReplaceEvaluation(
            evaluation_ref=_gen_ref('BER'),
            asset_id=asset.id,
            customer_id=asset.customer_id,
            proposed_repair_cost_inr=repair_cost,
            replacement_price_inr=repl_price,
            depreciated_book_value_inr=analysis['depreciated_book_value_inr'],
            annual_energy_savings_inr=analysis['annual_energy_savings_inr'],
            ber_ratio=analysis['ber_ratio'],
            payback_months=analysis['payback_months'],
            recommendation=analysis['recommendation'],
            rationale=analysis['rationale'],
        )
        db.session.add(ev)
        db.session.commit()
        return ev.to_dict()

    @staticmethod
    def list_evaluations(customer_id: int | None = None) -> list[dict]:
        query = RepairReplaceEvaluation.query
        if customer_id is not None:
            query = query.filter_by(customer_id=customer_id)
        return [r.to_dict() for r in query.order_by(RepairReplaceEvaluation.id.desc()).all()]

    @staticmethod
    def get_fleet_overview(customer_id: int | None = None) -> dict:
        assets = AssetLifecycleService.list_assets(customer_id=customer_id)
        pm_all = AssetLifecycleService.list_pm_schedules(customer_id=customer_id)
        evals = AssetLifecycleService.list_evaluations(customer_id=customer_id)
        critical_events = ApplianceErrorTelemetry.query.filter_by(severity='CRITICAL')
        if customer_id is not None:
            critical_events = critical_events.filter_by(customer_id=customer_id)

        avg_health = round(sum(a['health_score'] for a in assets) / max(1, len(assets)), 1) if assets else 100.0
        total_book_value = round(sum(a['depreciation']['declining_book_value_inr'] for a in assets), 2)
        due_pm = sum(1 for p in pm_all if p['status'] in {'DUE_SOON', 'OVERDUE', 'SCHEDULED'})
        replace_candidates = sum(1 for e in evals if e['recommendation'] == 'REPLACE_RECOMMENDED')

        return {
            'total_assets': len(assets),
            'avg_health_score': avg_health,
            'total_book_value_inr': total_book_value,
            'pending_pm_tasks': due_pm,
            'critical_error_alerts': critical_events.count(),
            'replace_recommended_count': replace_candidates,
            'recent_assets': assets[:10],
            'upcoming_pm': pm_all[:10],
        }

    @staticmethod
    def export_fleet_csv(customer_id: int | None = None) -> str:
        assets = AssetLifecycleService.list_assets(customer_id=customer_id)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            'asset_code', 'customer_id', 'category', 'brand', 'model_number',
            'purchase_date', 'purchase_price_inr', 'book_value_inr', 'health_score', 'status',
        ])
        for a in assets:
            writer.writerow([
                a['asset_code'], a['customer_id'], a['category'], a['brand'], a['model_number'],
                a['purchase_date'], a['purchase_price_inr'], a['depreciation']['declining_book_value_inr'],
                a['health_score'], a['status'],
            ])
        return buf.getvalue()
