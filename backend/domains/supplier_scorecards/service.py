"""
FIXCONNECT - Supplier Scorecards, KYC & CAPA Governance Service
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional
import uuid

from backend.extensions import db
from backend.domains.supplier_scorecards.models import (
    SupplierCAPAAction,
    SupplierDeliveryMetric,
    SupplierProfile,
)
from backend.domains.supplier_scorecards.scoring_engine import (
    determine_tier_transition,
    evaluate_delivery_metric,
)
from backend.domains.supplier_scorecards.validators import (
    SupplierScorecardError,
    validate_blacklist_payload,
    validate_capa_issue_payload,
    validate_capa_transition_payload,
    validate_delivery_metric_payload,
    validate_kyc_payload,
    validate_reinstate_payload,
    validate_supplier_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


ALLOWED_CAPA_TRANSITIONS = {
    'OPEN': {'SUBMITTED', 'ESCALATED', 'VERIFIED_CLOSED'},
    'SUBMITTED': {'VERIFIED_CLOSED', 'ESCALATED'},
    'ESCALATED': {'SUBMITTED', 'VERIFIED_CLOSED'},
    'VERIFIED_CLOSED': set(),
}


class SupplierScorecardService:
    """Service layer managing supplier onboarding, KYC, periodic scorecards, CAPA & tiering."""

    @staticmethod
    def create_supplier(payload: Dict[str, Any]) -> Dict[str, Any]:
        clean = validate_supplier_payload(payload)
        if SupplierProfile.query.filter_by(gstin=clean['gstin']).first():
            raise SupplierScorecardError(
                f"Supplier with GSTIN {clean['gstin']} already exists",
                status_code=409,
            )

        supplier_code = clean['supplier_code'] or _gen_ref('SUP')
        if SupplierProfile.query.filter_by(supplier_code=supplier_code).first():
            raise SupplierScorecardError(
                f"Supplier code {supplier_code} already exists",
                status_code=409,
            )

        supplier = SupplierProfile(
            supplier_code=supplier_code,
            legal_name=clean['legal_name'],
            gstin=clean['gstin'],
            pan_number=clean['pan_number'],
            msme_udyam_ref=clean['msme_udyam_ref'],
            kyc_verified=clean['kyc_verified'],
            tier=clean['tier'],
            credit_days=clean['credit_days'],
        )
        db.session.add(supplier)
        db.session.commit()
        return supplier.to_dict()

    @staticmethod
    def list_suppliers(
        *,
        tier: Optional[str] = None,
        kyc_verified: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = SupplierProfile.query
        if tier:
            query = query.filter(SupplierProfile.tier == tier.strip().upper())
        if kyc_verified is not None and str(kyc_verified).strip() != '':
            flag = str(kyc_verified).strip().lower() in ('1', 'true', 'yes')
            query = query.filter(SupplierProfile.kyc_verified.is_(flag))
        if search and search.strip():
            term = f"%{search.strip()}%"
            query = query.filter(
                db.or_(
                    SupplierProfile.legal_name.ilike(term),
                    SupplierProfile.supplier_code.ilike(term),
                    SupplierProfile.gstin.ilike(term),
                )
            )

        suppliers = query.order_by(SupplierProfile.created_at.desc()).all()
        results: List[Dict[str, Any]] = []
        for s in suppliers:
            row = s.to_dict()
            latest = s.metrics[0] if s.metrics else None
            open_capas = sum(1 for c in s.capa_actions if c.status != 'VERIFIED_CLOSED')
            row['latest_score'] = float(latest.composite_score) if latest else None
            row['latest_grade'] = latest.rating_grade if latest else None
            row['latest_period'] = latest.period_month if latest else None
            row['latest_defect_ppm'] = float(latest.defect_ppm) if latest else None
            row['open_capa_count'] = open_capas
            results.append(row)
        return results

    @staticmethod
    def get_supplier_detail(supplier_id: int) -> Dict[str, Any]:
        supplier = db.session.get(SupplierProfile, supplier_id)
        if not supplier:
            raise SupplierScorecardError("Supplier not found", status_code=404)

        metrics = [m.to_dict() for m in supplier.metrics]
        capas = [c.to_dict() for c in supplier.capa_actions]

        if metrics:
            avg_score = round(sum(m['composite_score'] for m in metrics) / len(metrics), 2)
            avg_otd = round(sum(m['otd_pct'] for m in metrics) / len(metrics), 2)
            avg_ppm = round(sum(m['defect_ppm'] for m in metrics) / len(metrics), 2)
        else:
            avg_score = None
            avg_otd = None
            avg_ppm = None

        data = supplier.to_dict()
        data['metrics'] = metrics
        data['capa_actions'] = capas
        data['rolling_summary'] = {
            'evaluation_count': len(metrics),
            'avg_composite_score': avg_score,
            'avg_otd_pct': avg_otd,
            'avg_defect_ppm': avg_ppm,
            'open_capa_count': sum(1 for c in capas if c['status'] != 'VERIFIED_CLOSED'),
        }
        return data

    @staticmethod
    def verify_kyc(supplier_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        supplier = db.session.get(SupplierProfile, supplier_id)
        if not supplier:
            raise SupplierScorecardError("Supplier not found", status_code=404)
        if supplier.tier == 'BLACKLISTED':
            raise SupplierScorecardError(
                "Cannot verify KYC on a BLACKLISTED supplier; reinstate first",
                status_code=409,
            )

        clean = validate_kyc_payload(payload)
        supplier.kyc_verified = clean['kyc_verified']
        if clean['pan_number']:
            supplier.pan_number = clean['pan_number']
        if clean['msme_udyam_ref']:
            supplier.msme_udyam_ref = clean['msme_udyam_ref']
        db.session.commit()
        return supplier.to_dict()

    @staticmethod
    def record_delivery_metric(supplier_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        supplier = db.session.get(SupplierProfile, supplier_id)
        if not supplier:
            raise SupplierScorecardError("Supplier not found", status_code=404)
        if supplier.tier == 'BLACKLISTED':
            raise SupplierScorecardError(
                "Cannot record delivery scorecard for BLACKLISTED supplier",
                status_code=409,
            )

        clean = validate_delivery_metric_payload(payload)
        existing = SupplierDeliveryMetric.query.filter_by(
            supplier_id=supplier.id,
            period_month=clean['period_month'],
        ).first()
        if existing:
            raise SupplierScorecardError(
                f"Delivery scorecard for period {clean['period_month']} already recorded",
                status_code=409,
            )

        evaluated = evaluate_delivery_metric(
            total_orders=clean['total_orders'],
            on_time_orders=clean['on_time_orders'],
            units_supplied=clean['units_supplied'],
            defective_units=clean['defective_units'],
            invoice_accuracy_pct=clean['invoice_accuracy_pct'],
            kyc_verified=bool(supplier.kyc_verified),
        )

        metric = SupplierDeliveryMetric(
            eval_ref=_gen_ref('EVAL'),
            supplier_id=supplier.id,
            period_month=clean['period_month'],
            total_orders=clean['total_orders'],
            on_time_orders=clean['on_time_orders'],
            units_supplied=clean['units_supplied'],
            defective_units=clean['defective_units'],
            invoice_accuracy_pct=clean['invoice_accuracy_pct'],
            lead_time_avg_days=clean['lead_time_avg_days'],
            otd_pct=evaluated['otd_pct'],
            defect_ppm=evaluated['defect_ppm'],
            composite_score=evaluated['composite_score'],
            rating_grade=evaluated['rating_grade'],
        )
        db.session.add(metric)
        db.session.flush()

        all_metrics = (
            SupplierDeliveryMetric.query.filter_by(supplier_id=supplier.id)
            .order_by(SupplierDeliveryMetric.period_month.desc())
            .all()
        )
        transition = determine_tier_transition(
            supplier.tier,
            [
                {
                    'period_month': m.period_month,
                    'composite_score': m.composite_score,
                    'defect_ppm': m.defect_ppm,
                    'rating_grade': m.rating_grade,
                }
                for m in all_metrics
            ],
        )

        if transition['downgraded']:
            supplier.tier = transition['new_tier']
            if transition['new_tier'] == 'BLACKLISTED':
                supplier.blacklist_reason = transition['reason']

        db.session.commit()
        return {
            'metric': metric.to_dict(),
            'supplier': supplier.to_dict(),
            'tier_transition': transition,
        }

    @staticmethod
    def list_supplier_metrics(supplier_id: int) -> List[Dict[str, Any]]:
        supplier = db.session.get(SupplierProfile, supplier_id)
        if not supplier:
            raise SupplierScorecardError("Supplier not found", status_code=404)
        return [m.to_dict() for m in supplier.metrics]

    @staticmethod
    def issue_capa(
        supplier_id: int,
        payload: Dict[str, Any],
        *,
        actor_user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        supplier = db.session.get(SupplierProfile, supplier_id)
        if not supplier:
            raise SupplierScorecardError("Supplier not found", status_code=404)

        clean = validate_capa_issue_payload(payload)
        capa = SupplierCAPAAction(
            capa_ref=_gen_ref('CAPA'),
            supplier_id=supplier.id,
            trigger_reason=clean['trigger_reason'],
            corrective_plan=clean['corrective_plan'],
            target_date=clean['target_date'],
            status='OPEN',
            issued_by_user_id=actor_user_id,
        )
        db.session.add(capa)
        db.session.commit()
        return capa.to_dict()

    @staticmethod
    def list_capas(
        *,
        status: Optional[str] = None,
        supplier_id: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        query = SupplierCAPAAction.query
        if status:
            query = query.filter(SupplierCAPAAction.status == status.strip().upper())
        if supplier_id is not None:
            query = query.filter(SupplierCAPAAction.supplier_id == supplier_id)

        rows = query.order_by(SupplierCAPAAction.created_at.desc()).all()
        enriched: List[Dict[str, Any]] = []
        for c in rows:
            item = c.to_dict()
            item['supplier_name'] = c.supplier.legal_name if c.supplier else None
            item['supplier_code'] = c.supplier.supplier_code if c.supplier else None
            enriched.append(item)
        return enriched

    @staticmethod
    def update_capa_status(capa_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        capa = db.session.get(SupplierCAPAAction, capa_id)
        if not capa:
            raise SupplierScorecardError("CAPA action not found", status_code=404)

        clean = validate_capa_transition_payload(payload)
        next_status = clean['status']
        if next_status == capa.status:
            if clean['corrective_plan']:
                capa.corrective_plan = clean['corrective_plan']
                db.session.commit()
            return capa.to_dict()

        allowed = ALLOWED_CAPA_TRANSITIONS.get(capa.status, set())
        if next_status not in allowed:
            raise SupplierScorecardError(
                f"Cannot transition CAPA {capa.capa_ref} from {capa.status} to {next_status}",
                status_code=409,
            )

        if clean['corrective_plan']:
            capa.corrective_plan = clean['corrective_plan']

        if next_status == 'SUBMITTED' and not capa.corrective_plan:
            raise SupplierScorecardError(
                "corrective_plan is required when submitting a CAPA action",
                status_code=400,
            )

        capa.status = next_status
        if next_status == 'VERIFIED_CLOSED':
            capa.closed_at = _utcnow()

        db.session.commit()
        return capa.to_dict()

    @staticmethod
    def close_capa(capa_id: int, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        merged = dict(payload or {})
        merged['status'] = 'VERIFIED_CLOSED'
        return SupplierScorecardService.update_capa_status(capa_id, merged)

    @staticmethod
    def blacklist_supplier(supplier_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        supplier = db.session.get(SupplierProfile, supplier_id)
        if not supplier:
            raise SupplierScorecardError("Supplier not found", status_code=404)
        if supplier.tier == 'BLACKLISTED':
            raise SupplierScorecardError("Supplier is already BLACKLISTED", status_code=409)

        reason = validate_blacklist_payload(payload)
        supplier.tier = 'BLACKLISTED'
        supplier.blacklist_reason = reason
        db.session.commit()
        return supplier.to_dict()

    @staticmethod
    def reinstate_supplier(
        supplier_id: int,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        supplier = db.session.get(SupplierProfile, supplier_id)
        if not supplier:
            raise SupplierScorecardError("Supplier not found", status_code=404)
        if supplier.tier != 'BLACKLISTED':
            raise SupplierScorecardError("Only BLACKLISTED suppliers can be reinstated", status_code=409)

        target_tier = validate_reinstate_payload(payload or {})
        supplier.tier = target_tier
        supplier.blacklist_reason = None
        db.session.commit()
        return supplier.to_dict()

    @staticmethod
    def get_dashboard_summary() -> Dict[str, Any]:
        suppliers = SupplierProfile.query.all()
        tier_counts = {'PREFERRED': 0, 'APPROVED': 0, 'PROBATION': 0, 'BLACKLISTED': 0}
        kyc_verified_count = 0
        for s in suppliers:
            if s.tier in tier_counts:
                tier_counts[s.tier] += 1
            if s.kyc_verified:
                kyc_verified_count += 1

        metrics = SupplierDeliveryMetric.query.all()
        avg_score = (
            round(sum(float(m.composite_score) for m in metrics) / len(metrics), 2)
            if metrics
            else 0.0
        )
        open_capas = SupplierCAPAAction.query.filter(
            SupplierCAPAAction.status != 'VERIFIED_CLOSED'
        ).count()
        escalated_capas = SupplierCAPAAction.query.filter_by(status='ESCALATED').count()

        return {
            'total_suppliers': len(suppliers),
            'kyc_verified_count': kyc_verified_count,
            'tier_counts': tier_counts,
            'total_evaluations': len(metrics),
            'avg_composite_score': avg_score,
            'open_capa_count': open_capas,
            'escalated_capa_count': escalated_capas,
        }
