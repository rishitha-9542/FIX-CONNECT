"""
FIXCONNECT - Warranty Claims Hub, Free Revisit Dispatch & Reserve Arbitration Service
Orchestrates reserve pool ledgers, repeat-defect clustering, INR 0 revisit dispatches,
technician rework chargeback assessments/appeals/adjudications, and executive analytics.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
import json
import uuid

from backend.extensions import db
from backend.domains.warranty_claims_hub.claims_arbitration_engine import (
    ZERO,
    arbitrate_liability_split,
    calculate_reserve_adequacy,
    classify_cluster_severity,
    export_arbitration_csv_text,
    match_best_cluster,
    normalize_symptom,
)
from backend.domains.warranty_claims_hub.models import (
    APPLIANCE_CATEGORIES,
    CHARGEBACK_STATUSES,
    CLUSTER_STATUSES,
    DISPATCH_STATUSES,
    FreeRevisitDispatch,
    RepeatDefectCluster,
    TechnicianReworkChargeback,
    WarrantyReservePool,
)
from backend.domains.warranty_claims_hub.validators import (
    APPEAL_WINDOW_DAYS,
    WarrantyConflictError,
    WarrantyNotFoundError,
    WarrantyPolicyError,
    WarrantyValidationError,
    parse_decimal,
    validate_chargeback_adjudication,
    validate_chargeback_appeal_bounds,
    validate_cluster_payload,
    validate_cluster_transition,
    validate_dispatch_transition,
    validate_enum,
    validate_month,
    validate_revisit_dispatch_payload,
    validate_reserve_pool_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _q(val: Decimal) -> Decimal:
    return Decimal(str(val)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def _refresh_pool_solvency(pool: WarrantyReservePool, open_claims_count: int = 0) -> dict:
    adequacy = calculate_reserve_adequacy(
        current_balance_inr=Decimal(str(pool.current_balance_inr or '0.00')),
        committed_liability_inr=Decimal(str(pool.committed_liability_inr or '0.00')),
        minimum_solvency_floor_inr=Decimal(str(pool.minimum_solvency_floor_inr or '10000.00')),
        open_claims_count=open_claims_count,
    )
    pool.solvency_status = adequacy['solvency_status']
    return adequacy


def _find_active_pool(period_month: str, appliance_category: str) -> WarrantyReservePool | None:
    pool = WarrantyReservePool.query.filter_by(
        period_month=period_month,
        appliance_category=appliance_category,
    ).first()
    if pool:
        return pool
    return WarrantyReservePool.query.filter_by(
        period_month=period_month,
        appliance_category='ALL',
    ).first()


class WarrantyClaimsHubService:
    """Service layer for Domain 30 Warranty Claims Hub & Reserve Arbitration."""

    # ------------------------------------------------------------------
    # 1. Warranty Reserve Pool Ledger
    # ------------------------------------------------------------------
    @staticmethod
    def create_or_upsert_reserve_pool(payload: dict, actor_user_id: int | None = None) -> dict:
        data = validate_reserve_pool_payload(payload)
        existing = WarrantyReservePool.query.filter_by(
            period_month=data['period_month'],
            appliance_category=data['appliance_category'],
        ).first()

        if existing and not data['upsert']:
            raise WarrantyConflictError(
                f"Reserve pool already exists for {data['period_month']} / {data['appliance_category']}."
            )

        if existing:
            delta = _q(data['opening_balance_inr'] - Decimal(str(existing.opening_balance_inr or '0.00')))
            existing.opening_balance_inr = data['opening_balance_inr']
            existing.current_balance_inr = _q(Decimal(str(existing.current_balance_inr or '0.00')) + delta)
            existing.minimum_solvency_floor_inr = data['minimum_solvency_floor_inr']
            existing.last_ledger_note = data['note']
            existing.managed_by_user_id = actor_user_id or existing.managed_by_user_id
            pool = existing
            action = 'updated'
        else:
            code = (
                f"WRP-{data['appliance_category'][:4]}-"
                f"{data['period_month'].replace('-', '')}-{uuid.uuid4().hex[:4].upper()}"
            )
            pool = WarrantyReservePool(
                pool_code=code,
                period_month=data['period_month'],
                appliance_category=data['appliance_category'],
                opening_balance_inr=data['opening_balance_inr'],
                total_topped_up_inr=ZERO,
                total_drawn_down_inr=ZERO,
                current_balance_inr=data['opening_balance_inr'],
                committed_liability_inr=ZERO,
                minimum_solvency_floor_inr=data['minimum_solvency_floor_inr'],
                last_ledger_note=data['note'],
                managed_by_user_id=actor_user_id,
            )
            db.session.add(pool)
            action = 'created'

        adequacy = _refresh_pool_solvency(pool)
        db.session.commit()
        return {'action': action, 'pool': pool.to_dict(), 'adequacy': adequacy}

    @staticmethod
    def list_reserve_pools(
        period_month: str | None = None,
        appliance_category: str | None = None,
        solvency_status: str | None = None,
    ) -> list[dict]:
        query = WarrantyReservePool.query
        if period_month:
            query = query.filter_by(period_month=validate_month(period_month, 'period_month'))
        if appliance_category:
            query = query.filter_by(
                appliance_category=validate_enum(appliance_category, APPLIANCE_CATEGORIES, 'appliance_category')
            )
        if solvency_status:
            norm = str(solvency_status).strip().upper()
            query = query.filter_by(solvency_status=norm)
        rows = query.order_by(WarrantyReservePool.period_month.desc(), WarrantyReservePool.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_reserve_pool(pool_id: int) -> dict:
        pool = db.session.get(WarrantyReservePool, pool_id)
        if not pool:
            raise WarrantyNotFoundError(f"Warranty reserve pool {pool_id} not found.")
        return pool.to_dict()

    @staticmethod
    def top_up_reserve_pool(
        pool_id: int,
        amount_inr,
        note: str | None = None,
        actor_user_id: int | None = None,
    ) -> dict:
        pool = db.session.get(WarrantyReservePool, pool_id)
        if not pool:
            raise WarrantyNotFoundError(f"Warranty reserve pool {pool_id} not found.")
        amt = parse_decimal(amount_inr, 'amount_inr', min_val=Decimal('1.00'))

        pool.total_topped_up_inr = _q(Decimal(str(pool.total_topped_up_inr or '0.00')) + amt)
        pool.current_balance_inr = _q(Decimal(str(pool.current_balance_inr or '0.00')) + amt)
        pool.last_ledger_note = str(note or f"Top-up of INR {amt}").strip()[:500]
        if actor_user_id is not None:
            pool.managed_by_user_id = actor_user_id
        adequacy = _refresh_pool_solvency(pool)
        db.session.commit()
        return {'pool': pool.to_dict(), 'adequacy': adequacy}

    @staticmethod
    def draw_down_reserve_pool(
        pool_id: int,
        amount_inr,
        note: str | None = None,
        actor_user_id: int | None = None,
    ) -> dict:
        pool = db.session.get(WarrantyReservePool, pool_id)
        if not pool:
            raise WarrantyNotFoundError(f"Warranty reserve pool {pool_id} not found.")
        amt = parse_decimal(amount_inr, 'amount_inr', min_val=Decimal('1.00'))
        curr = Decimal(str(pool.current_balance_inr or '0.00'))
        if amt > curr:
            raise WarrantyPolicyError(
                f"Insufficient reserve balance ({curr}) for drawdown of {amt}."
            )

        pool.total_drawn_down_inr = _q(Decimal(str(pool.total_drawn_down_inr or '0.00')) + amt)
        pool.current_balance_inr = _q(curr - amt)
        pool.last_ledger_note = str(note or f"Drawdown of INR {amt}").strip()[:500]
        if actor_user_id is not None:
            pool.managed_by_user_id = actor_user_id
        adequacy = _refresh_pool_solvency(pool)
        db.session.commit()
        return {'pool': pool.to_dict(), 'adequacy': adequacy}

    @staticmethod
    def evaluate_pool_adequacy(pool_id: int, avg_monthly_burn_inr=None) -> dict:
        pool = db.session.get(WarrantyReservePool, pool_id)
        if not pool:
            raise WarrantyNotFoundError(f"Warranty reserve pool {pool_id} not found.")

        open_dispatches = FreeRevisitDispatch.query.filter(
            FreeRevisitDispatch.reserve_pool_id == pool.id,
            FreeRevisitDispatch.dispatch_status.in_(('SCHEDULED', 'EN_ROUTE', 'IN_PROGRESS')),
        ).count()
        burn = parse_decimal(
            avg_monthly_burn_inr,
            'avg_monthly_burn_inr',
            min_val=ZERO,
            default=Decimal(str(pool.total_drawn_down_inr or '0.00')),
        )
        adequacy = calculate_reserve_adequacy(
            current_balance_inr=Decimal(str(pool.current_balance_inr or '0.00')),
            committed_liability_inr=Decimal(str(pool.committed_liability_inr or '0.00')),
            minimum_solvency_floor_inr=Decimal(str(pool.minimum_solvency_floor_inr or '10000.00')),
            avg_monthly_burn_inr=burn,
            open_claims_count=open_dispatches,
        )
        return {'pool': pool.to_dict(), 'adequacy': adequacy}

    # ------------------------------------------------------------------
    # 2. Root-Cause Repeat-Defect Clustering
    # ------------------------------------------------------------------
    @staticmethod
    def create_or_link_cluster(payload: dict, actor_user_id: int | None = None) -> dict:
        data = validate_cluster_payload(payload)
        existing_rows = RepeatDefectCluster.query.filter_by(
            appliance_category=data['appliance_category']
        ).all()
        matched = match_best_cluster(
            appliance_category=data['appliance_category'],
            symptom=data['symptom'],
            existing_clusters=[r.to_dict() for r in existing_rows],
        )

        if matched:
            cluster = db.session.get(RepeatDefectCluster, matched['id'])
            bookings = json.loads(cluster.affected_bookings_json or '[]')
            techs = json.loads(cluster.affected_technicians_json or '[]')
            prev_count = cluster.claim_count
            new_count = prev_count + 1
            if data['booking_id'] and data['booking_id'] not in bookings:
                bookings.append(data['booking_id'])
            if data['technician_id'] is not None and data['technician_id'] not in techs:
                techs.append(data['technician_id'])
            new_avg = ((float(cluster.avg_days_since_repair) * prev_count) + data['days_since_repair']) / new_count

            cluster.claim_count = new_count
            cluster.affected_bookings_json = json.dumps(bookings)
            cluster.affected_technicians_json = json.dumps(techs)
            cluster.avg_days_since_repair = round(new_avg, 2)
            cluster.severity_tier = classify_cluster_severity(new_count, new_avg)
            if data['oem_part_sku'] and not cluster.oem_part_sku:
                cluster.oem_part_sku = data['oem_part_sku']
            action = 'linked'
            similarity_score = matched['similarity_score']
        else:
            norm_sym = normalize_symptom(data['symptom'])
            label = data['root_cause_label'] or f"{data['appliance_category']} :: {norm_sym.replace('_', ' ').title()}"
            bookings = [data['booking_id']] if data['booking_id'] else []
            techs = [data['technician_id']] if data['technician_id'] is not None else []
            severity = classify_cluster_severity(1, data['days_since_repair'])
            cluster = RepeatDefectCluster(
                cluster_code=f"RDC-{data['appliance_category'][:4]}-{uuid.uuid4().hex[:6].upper()}",
                appliance_category=data['appliance_category'],
                normalized_symptom=norm_sym[:160],
                root_cause_label=label,
                primary_fault_party=data['fault_party'],
                oem_part_sku=data['oem_part_sku'],
                claim_count=1,
                affected_bookings_json=json.dumps(bookings),
                affected_technicians_json=json.dumps(techs),
                avg_days_since_repair=float(data['days_since_repair']),
                severity_tier=severity,
                status='OPEN',
                created_by_user_id=actor_user_id,
            )
            db.session.add(cluster)
            action = 'created'
            similarity_score = 1.0

        db.session.commit()
        return {
            'action': action,
            'similarity_score': similarity_score,
            'cluster': cluster.to_dict(),
        }

    @staticmethod
    def list_defect_clusters(
        appliance_category: str | None = None,
        status: str | None = None,
        severity_tier: str | None = None,
    ) -> list[dict]:
        query = RepeatDefectCluster.query
        if appliance_category:
            query = query.filter_by(
                appliance_category=validate_enum(appliance_category, APPLIANCE_CATEGORIES, 'appliance_category')
            )
        if status:
            query = query.filter_by(status=validate_enum(status, CLUSTER_STATUSES, 'status'))
        if severity_tier:
            query = query.filter_by(severity_tier=str(severity_tier).strip().upper())
        rows = query.order_by(RepeatDefectCluster.claim_count.desc(), RepeatDefectCluster.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def transition_cluster(
        cluster_id: int,
        next_status: str,
        root_cause_label: str | None = None,
        escalation_notes: str | None = None,
    ) -> dict:
        cluster = db.session.get(RepeatDefectCluster, cluster_id)
        if not cluster:
            raise WarrantyNotFoundError(f"Defect cluster {cluster_id} not found.")
        target = validate_cluster_transition(cluster.status, next_status)
        cluster.status = target
        if root_cause_label:
            cluster.root_cause_label = str(root_cause_label).strip()[:160]
        if escalation_notes is not None:
            cluster.escalation_notes = str(escalation_notes).strip()[:1000]
        db.session.commit()
        return cluster.to_dict()

    # ------------------------------------------------------------------
    # 3. INR 0 Free Revisit Dispatch & Fault-Split Arbitration
    # ------------------------------------------------------------------
    @staticmethod
    def schedule_free_revisit(payload: dict, actor_user_id: int | None = None) -> dict:
        data = validate_revisit_dispatch_payload(payload)

        # Resolve or validate reserve pool
        pool = None
        if data['reserve_pool_id'] is not None:
            pool = db.session.get(WarrantyReservePool, data['reserve_pool_id'])
            if not pool:
                raise WarrantyNotFoundError(f"Warranty reserve pool {data['reserve_pool_id']} not found.")
        else:
            period_month = data['claim_filed_at'].strftime('%Y-%m')
            pool = _find_active_pool(period_month, data['appliance_category'])

        # Resolve or auto-cluster repeat defect
        cluster = None
        if data['cluster_id'] is not None:
            cluster = db.session.get(RepeatDefectCluster, data['cluster_id'])
            if not cluster:
                raise WarrantyNotFoundError(f"Defect cluster {data['cluster_id']} not found.")
            bookings = json.loads(cluster.affected_bookings_json or '[]')
            techs = json.loads(cluster.affected_technicians_json or '[]')
            prev_count = cluster.claim_count
            new_count = prev_count + 1
            if data['original_booking_id'] not in bookings:
                bookings.append(data['original_booking_id'])
            if data['original_technician_id'] not in techs:
                techs.append(data['original_technician_id'])
            new_avg = ((float(cluster.avg_days_since_repair) * prev_count) + data['days_since_repair']) / new_count
            cluster.claim_count = new_count
            cluster.affected_bookings_json = json.dumps(bookings)
            cluster.affected_technicians_json = json.dumps(techs)
            cluster.avg_days_since_repair = round(new_avg, 2)
            cluster.severity_tier = classify_cluster_severity(new_count, new_avg)
        elif data['auto_cluster']:
            cluster_res = WarrantyClaimsHubService.create_or_link_cluster(
                {
                    'appliance_category': data['appliance_category'],
                    'symptom': data['symptom'],
                    'fault_party': data['fault_party'],
                    'booking_id': data['original_booking_id'],
                    'technician_id': data['original_technician_id'],
                    'days_since_repair': data['days_since_repair'],
                    'oem_part_sku': data['oem_part_sku'],
                },
                actor_user_id=actor_user_id,
            )
            cluster = db.session.get(RepeatDefectCluster, cluster_res['cluster']['id'])

        # Count prior revisits for original technician to feed repeat surcharge
        prior_repeats = data['prior_repeat_count']
        if prior_repeats == 0:
            prior_repeats = FreeRevisitDispatch.query.filter_by(
                original_technician_id=data['original_technician_id'],
                fault_party='TECHNICIAN_WORKMANSHIP',
            ).count()

        split = arbitrate_liability_split(
            estimated_revisit_cost_inr=data['estimated_revisit_cost_inr'],
            fault_party=data['fault_party'],
            days_since_repair=data['days_since_repair'],
            prior_repeat_count=prior_repeats,
            has_oem_batch_defect=data['has_oem_batch_defect'],
            customer_tamper_evidence=data['customer_tamper_evidence'],
            custom_tech_pct=data['custom_tech_pct'],
        )

        dispatch = FreeRevisitDispatch(
            dispatch_code=f"FRD-{data['claim_filed_at'].strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}",
            original_booking_id=data['original_booking_id'],
            warranty_claim_id=data['warranty_claim_id'],
            cluster_id=cluster.id if cluster else None,
            reserve_pool_id=pool.id if pool else None,
            customer_id=data['customer_id'],
            original_technician_id=data['original_technician_id'],
            assigned_technician_id=data['assigned_technician_id'],
            appliance_category=data['appliance_category'],
            symptom=data['symptom'],
            repair_completed_at=data['repair_completed_at'],
            claim_filed_at=data['claim_filed_at'],
            days_since_repair=data['days_since_repair'],
            scheduled_date=data['scheduled_date'],
            time_slot=data['time_slot'],
            inspection_fee_inr=ZERO,
            labor_fee_inr=ZERO,
            estimated_revisit_cost_inr=data['estimated_revisit_cost_inr'],
            fault_party=split['effective_fault_party'],
            tech_liability_pct=split['tech_liability_pct'],
            oem_liability_pct=split['oem_liability_pct'],
            reserve_liability_pct=split['reserve_liability_pct'],
            customer_misuse_pct=split['customer_misuse_pct'],
            dispatch_status='SCHEDULED',
            dispatched_by_user_id=actor_user_id,
        )
        db.session.add(dispatch)
        db.session.flush()

        # Reserve pool commitment
        if pool and split['reserve_drawdown_inr'] > ZERO:
            pool.committed_liability_inr = _q(
                Decimal(str(pool.committed_liability_inr or '0.00')) + split['reserve_drawdown_inr']
            )
            _refresh_pool_solvency(pool)

        # Assess technician rework chargeback when tech share > 0
        chargeback = None
        if split['tech_chargeback_inr'] > ZERO:
            now = _utcnow()
            chargeback = TechnicianReworkChargeback(
                chargeback_code=f"TRC-{now.strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}",
                revisit_dispatch_id=dispatch.id,
                technician_id=data['original_technician_id'],
                reserve_pool_id=pool.id if pool else None,
                base_rework_cost_inr=data['estimated_revisit_cost_inr'],
                liability_ratio_pct=split['tech_liability_pct'],
                chargeback_amount_inr=split['tech_chargeback_inr'],
                status='ASSESSED',
                rationale=split['rationale'],
                appeal_deadline_at=now + timedelta(days=APPEAL_WINDOW_DAYS),
            )
            db.session.add(chargeback)

        db.session.commit()
        return {
            'dispatch': dispatch.to_dict(),
            'cluster': cluster.to_dict() if cluster else None,
            'chargeback': chargeback.to_dict() if chargeback else None,
            'arbitration': {
                'effective_fault_party': split['effective_fault_party'],
                'tech_chargeback_inr': float(split['tech_chargeback_inr']),
                'oem_recovery_inr': float(split['oem_recovery_inr']),
                'reserve_drawdown_inr': float(split['reserve_drawdown_inr']),
                'customer_inspection_fee_inr': 0.0,
                'customer_labor_fee_inr': 0.0,
                'rationale': split['rationale'],
            },
        }

    @staticmethod
    def list_revisit_dispatches(
        dispatch_status: str | None = None,
        technician_id: int | None = None,
        customer_id: int | None = None,
        appliance_category: str | None = None,
    ) -> list[dict]:
        query = FreeRevisitDispatch.query
        if dispatch_status:
            query = query.filter_by(
                dispatch_status=validate_enum(dispatch_status, DISPATCH_STATUSES, 'dispatch_status')
            )
        if technician_id is not None:
            query = query.filter(
                (FreeRevisitDispatch.assigned_technician_id == technician_id)
                | (FreeRevisitDispatch.original_technician_id == technician_id)
            )
        if customer_id is not None:
            query = query.filter_by(customer_id=customer_id)
        if appliance_category:
            query = query.filter_by(
                appliance_category=validate_enum(appliance_category, APPLIANCE_CATEGORIES, 'appliance_category')
            )
        rows = query.order_by(FreeRevisitDispatch.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_revisit_dispatch(dispatch_id: int) -> FreeRevisitDispatch:
        dispatch = db.session.get(FreeRevisitDispatch, dispatch_id)
        if not dispatch:
            raise WarrantyNotFoundError(f"Free revisit dispatch {dispatch_id} not found.")
        return dispatch

    @staticmethod
    def transition_revisit_dispatch(
        dispatch_id: int,
        next_status: str,
        resolution_notes: str | None = None,
    ) -> dict:
        dispatch = WarrantyClaimsHubService.get_revisit_dispatch(dispatch_id)
        target = validate_dispatch_transition(dispatch.dispatch_status, next_status)
        dispatch.dispatch_status = target
        if resolution_notes is not None:
            dispatch.resolution_notes = str(resolution_notes).strip()[:1000]

        reserve_share = _q(
            Decimal(str(dispatch.estimated_revisit_cost_inr or '0.00'))
            * Decimal(str(dispatch.reserve_liability_pct or '0.00'))
            / Decimal('100.00')
        )
        pool = db.session.get(WarrantyReservePool, dispatch.reserve_pool_id) if dispatch.reserve_pool_id else None

        if target == 'COMPLETED':
            dispatch.completed_at = _utcnow()
            if pool and reserve_share > ZERO:
                pool.committed_liability_inr = max(
                    ZERO,
                    _q(Decimal(str(pool.committed_liability_inr or '0.00')) - reserve_share),
                )
                pool.total_drawn_down_inr = _q(
                    Decimal(str(pool.total_drawn_down_inr or '0.00')) + reserve_share
                )
                pool.current_balance_inr = _q(
                    Decimal(str(pool.current_balance_inr or '0.00')) - reserve_share
                )
                pool.last_ledger_note = f"Settled revisit {dispatch.dispatch_code} reserve share INR {reserve_share}"
                _refresh_pool_solvency(pool)
        elif target == 'CANCELLED':
            if pool and reserve_share > ZERO:
                pool.committed_liability_inr = max(
                    ZERO,
                    _q(Decimal(str(pool.committed_liability_inr or '0.00')) - reserve_share),
                )
                _refresh_pool_solvency(pool)

        db.session.commit()
        return dispatch.to_dict()

    # ------------------------------------------------------------------
    # 4. Technician Rework Chargebacks & Appeals
    # ------------------------------------------------------------------
    @staticmethod
    def list_chargebacks(
        technician_ids: set[int] | None = None,
        status: str | None = None,
    ) -> list[dict]:
        query = TechnicianReworkChargeback.query
        if technician_ids is not None:
            query = query.filter(TechnicianReworkChargeback.technician_id.in_(list(technician_ids)))
        if status:
            query = query.filter_by(status=validate_enum(status, CHARGEBACK_STATUSES, 'status'))
        rows = query.order_by(TechnicianReworkChargeback.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_chargeback(chargeback_id: int) -> TechnicianReworkChargeback:
        cb = db.session.get(TechnicianReworkChargeback, chargeback_id)
        if not cb:
            raise WarrantyNotFoundError(f"Rework chargeback {chargeback_id} not found.")
        return cb

    @staticmethod
    def submit_chargeback_appeal(
        chargeback_id: int,
        allowed_technician_ids: set[int],
        appeal_reason: str,
    ) -> dict:
        cb = WarrantyClaimsHubService.get_chargeback(chargeback_id)
        if cb.technician_id not in allowed_technician_ids:
            raise WarrantyHubError_Forbidden("You can only appeal your own rework chargebacks.")
        clean_reason = validate_chargeback_appeal_bounds(cb, appeal_reason)
        cb.status = 'APPEALED'
        cb.appeal_reason = clean_reason
        cb.appealed_at = _utcnow()
        db.session.commit()
        return cb.to_dict()

    @staticmethod
    def adjudicate_chargeback(
        chargeback_id: int,
        decision: str,
        adjusted_amount_inr=None,
        adjudication_notes: str = '',
        actor_user_id: int | None = None,
    ) -> dict:
        cb = WarrantyClaimsHubService.get_chargeback(chargeback_id)
        adj = validate_chargeback_adjudication(
            cb,
            decision=decision,
            adjusted_amount=adjusted_amount_inr,
            notes=adjudication_notes,
        )
        prev_effective = (
            Decimal(str(cb.adjudicated_amount_inr))
            if cb.adjudicated_amount_inr is not None
            else Decimal(str(cb.chargeback_amount_inr))
        )
        new_effective = adj['adjudicated_amount_inr']
        waived_delta = max(ZERO, _q(prev_effective - new_effective))

        cb.status = adj['next_status']
        cb.adjudicated_amount_inr = new_effective
        cb.adjudication_notes = adj['adjudication_notes']
        cb.adjudicated_by_user_id = actor_user_id
        cb.adjudicated_at = _utcnow()

        # Shift waived/reduced technician liability back onto warranty reserve pool if linked
        if waived_delta > ZERO and cb.reserve_pool_id:
            pool = db.session.get(WarrantyReservePool, cb.reserve_pool_id)
            dispatch = db.session.get(FreeRevisitDispatch, cb.revisit_dispatch_id)
            if pool:
                if dispatch and dispatch.dispatch_status == 'COMPLETED':
                    pool.total_drawn_down_inr = _q(Decimal(str(pool.total_drawn_down_inr or '0.00')) + waived_delta)
                    pool.current_balance_inr = _q(Decimal(str(pool.current_balance_inr or '0.00')) - waived_delta)
                else:
                    pool.committed_liability_inr = _q(Decimal(str(pool.committed_liability_inr or '0.00')) + waived_delta)
                pool.last_ledger_note = f"Chargeback {cb.chargeback_code} {cb.status}: absorbed INR {waived_delta}"
                _refresh_pool_solvency(pool)

        db.session.commit()
        return cb.to_dict()

    # ------------------------------------------------------------------
    # 5. Executive Reserve & Arbitration Analytics
    # ------------------------------------------------------------------
    @staticmethod
    def get_executive_analytics(period_month: str | None = None) -> dict:
        pool_query = WarrantyReservePool.query
        if period_month:
            pool_query = pool_query.filter_by(period_month=validate_month(period_month, 'period_month'))
        pools = pool_query.all()
        dispatches = FreeRevisitDispatch.query.all()
        clusters = RepeatDefectCluster.query.all()
        chargebacks = TechnicianReworkChargeback.query.all()

        total_balance = sum((Decimal(str(p.current_balance_inr or '0.00')) for p in pools), ZERO)
        total_committed = sum((Decimal(str(p.committed_liability_inr or '0.00')) for p in pools), ZERO)
        total_floor = sum((Decimal(str(p.minimum_solvency_floor_inr or '0.00')) for p in pools), ZERO)
        overall_solvency_ratio = round(float(total_balance / total_floor), 4) if total_floor > ZERO else 99.99

        zero_fee_compliant = all(
            Decimal(str(d.inspection_fee_inr or '0.00')) == ZERO
            and Decimal(str(d.labor_fee_inr or '0.00')) == ZERO
            for d in dispatches
        )

        by_category = {}
        for d in dispatches:
            cat = d.appliance_category
            bucket = by_category.setdefault(cat, {
                'appliance_category': cat,
                'revisit_count': 0,
                'completed_count': 0,
                'total_revisit_cost_inr': 0.0,
                'avg_days_since_repair': 0.0,
                '_days_sum': 0,
            })
            bucket['revisit_count'] += 1
            if d.dispatch_status == 'COMPLETED':
                bucket['completed_count'] += 1
            bucket['total_revisit_cost_inr'] = round(
                bucket['total_revisit_cost_inr'] + float(d.estimated_revisit_cost_inr or 0), 2
            )
            bucket['_days_sum'] += int(d.days_since_repair or 0)

        category_breakdown = []
        for cat, item in sorted(by_category.items()):
            cnt = item['revisit_count']
            item['avg_days_since_repair'] = round(item['_days_sum'] / cnt, 2) if cnt else 0.0
            del item['_days_sum']
            category_breakdown.append(item)

        tech_standings = {}
        for cb in chargebacks:
            tid = cb.technician_id
            st = tech_standings.setdefault(tid, {
                'technician_id': tid,
                'chargeback_count': 0,
                'appealed_count': 0,
                'waived_count': 0,
                'total_assessed_inr': 0.0,
                'total_effective_inr': 0.0,
            })
            st['chargeback_count'] += 1
            if cb.status == 'APPEALED':
                st['appealed_count'] += 1
            elif cb.status == 'WAIVED':
                st['waived_count'] += 1
            st['total_assessed_inr'] = round(st['total_assessed_inr'] + float(cb.chargeback_amount_inr or 0), 2)
            eff = cb.adjudicated_amount_inr if cb.adjudicated_amount_inr is not None else cb.chargeback_amount_inr
            st['total_effective_inr'] = round(st['total_effective_inr'] + float(eff or 0), 2)

        return {
            'reserve_summary': {
                'pool_count': len(pools),
                'total_balance_inr': float(_q(total_balance)),
                'total_committed_inr': float(_q(total_committed)),
                'net_free_balance_inr': float(_q(total_balance - total_committed)),
                'overall_solvency_ratio': overall_solvency_ratio,
                'underfunded_pools': sum(1 for p in pools if p.solvency_status == 'UNDERFUNDED'),
                'watch_pools': sum(1 for p in pools if p.solvency_status == 'WATCH'),
            },
            'revisit_summary': {
                'total_revisits': len(dispatches),
                'active_revisits': sum(
                    1 for d in dispatches if d.dispatch_status in ('SCHEDULED', 'EN_ROUTE', 'IN_PROGRESS')
                ),
                'completed_revisits': sum(1 for d in dispatches if d.dispatch_status == 'COMPLETED'),
                'zero_fee_invariant_verified': zero_fee_compliant,
            },
            'cluster_summary': {
                'total_clusters': len(clusters),
                'open_clusters': sum(1 for c in clusters if c.status != 'RESOLVED'),
                'critical_or_high_clusters': sum(
                    1 for c in clusters if c.severity_tier in ('CRITICAL', 'HIGH') and c.status != 'RESOLVED'
                ),
            },
            'chargeback_summary': {
                'total_chargebacks': len(chargebacks),
                'pending_appeals': sum(1 for c in chargebacks if c.status == 'APPEALED'),
                'total_assessed_inr': round(sum(float(c.chargeback_amount_inr or 0) for c in chargebacks), 2),
            },
            'category_breakdown': category_breakdown,
            'technician_standings': sorted(
                tech_standings.values(),
                key=lambda x: x['total_effective_inr'],
                reverse=True,
            ),
        }

    @staticmethod
    def export_arbitration_csv() -> str:
        dispatches = [d.to_dict() for d in FreeRevisitDispatch.query.order_by(FreeRevisitDispatch.id.desc()).all()]
        cb_map = {
            c.revisit_dispatch_id: c.to_dict()
            for c in TechnicianReworkChargeback.query.all()
        }
        return export_arbitration_csv_text(dispatches, cb_map)


class WarrantyHubError_Forbidden(WarrantyPolicyError):
    status_code = 403
