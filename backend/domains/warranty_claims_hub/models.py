"""
FIXCONNECT - Warranty Claims Hub, Free Revisit Dispatch & Reserve Arbitration ORM Models
Tables prefixed with `wc_` for warranty reserve pools, repeat-defect clusters,
INR 0 free revisit dispatches, and technician rework chargebacks.
"""

from datetime import datetime, timezone
from decimal import Decimal
import json

from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _safe_json(raw: str | None, default):
    if not raw:
        return default
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return default


APPLIANCE_CATEGORIES = (
    'AC',
    'REFRIGERATOR',
    'WASHING_MACHINE',
    'TV',
    'RO_PURIFIER',
    'MICROWAVE',
    'GEYSER',
    'ALL',
)
SOLVENCY_STATUSES = ('SOLVENT', 'WATCH', 'UNDERFUNDED')
FAULT_PARTIES = (
    'TECHNICIAN_WORKMANSHIP',
    'OEM_SPARE_PART',
    'CUSTOMER_MISUSE',
    'SHARED_FAULT',
)
CLUSTER_SEVERITIES = ('LOW', 'MODERATE', 'HIGH', 'CRITICAL')
CLUSTER_STATUSES = ('OPEN', 'INVESTIGATING', 'CAPA_TRIGGERED', 'RESOLVED')
TIME_SLOTS = ('MORNING', 'AFTERNOON', 'EVENING')
DISPATCH_STATUSES = ('SCHEDULED', 'EN_ROUTE', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')
CHARGEBACK_STATUSES = (
    'ASSESSED',
    'APPEALED',
    'WAIVED',
    'UPHELD',
    'PARTIAL_ADJUSTED',
    'SETTLED',
)


class WarrantyReservePool(db.Model):
    __tablename__ = 'wc_reserve_pools'
    __table_args__ = (
        db.UniqueConstraint(
            'period_month',
            'appliance_category',
            name='uq_wc_pool_period_category',
        ),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    pool_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    period_month = db.Column(db.String(7), nullable=False, index=True)
    appliance_category = db.Column(db.String(32), nullable=False, index=True)
    opening_balance_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    total_topped_up_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    total_drawn_down_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    current_balance_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    committed_liability_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    minimum_solvency_floor_inr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal('10000.00'))
    solvency_status = db.Column(db.String(24), nullable=False, default='SOLVENT', index=True)
    last_ledger_note = db.Column(db.Text, nullable=True)
    managed_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        curr = Decimal(str(self.current_balance_inr or '0.00'))
        committed = Decimal(str(self.committed_liability_inr or '0.00'))
        floor = Decimal(str(self.minimum_solvency_floor_inr or '0.00'))
        net_free = curr - committed
        solvency_ratio = round(float(curr / floor), 4) if floor > Decimal('0.00') else 99.99
        return {
            'id': self.id,
            'pool_code': self.pool_code,
            'period_month': self.period_month,
            'appliance_category': self.appliance_category,
            'opening_balance_inr': float(self.opening_balance_inr or 0),
            'total_topped_up_inr': float(self.total_topped_up_inr or 0),
            'total_drawn_down_inr': float(self.total_drawn_down_inr or 0),
            'current_balance_inr': float(curr),
            'committed_liability_inr': float(committed),
            'net_free_balance_inr': float(net_free),
            'minimum_solvency_floor_inr': float(floor),
            'solvency_ratio': solvency_ratio,
            'solvency_status': self.solvency_status,
            'last_ledger_note': self.last_ledger_note,
            'managed_by_user_id': self.managed_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class RepeatDefectCluster(db.Model):
    __tablename__ = 'wc_defect_clusters'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    cluster_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    appliance_category = db.Column(db.String(32), nullable=False, index=True)
    normalized_symptom = db.Column(db.String(160), nullable=False, index=True)
    root_cause_label = db.Column(db.String(160), nullable=False)
    primary_fault_party = db.Column(db.String(32), nullable=False, default='TECHNICIAN_WORKMANSHIP', index=True)
    oem_part_sku = db.Column(db.String(64), nullable=True, index=True)
    claim_count = db.Column(db.Integer, nullable=False, default=1)
    affected_bookings_json = db.Column(db.Text, nullable=False, default='[]')
    affected_technicians_json = db.Column(db.Text, nullable=False, default='[]')
    avg_days_since_repair = db.Column(db.Float, nullable=False, default=0.0)
    severity_tier = db.Column(db.String(24), nullable=False, default='LOW')
    status = db.Column(db.String(24), nullable=False, default='OPEN', index=True)
    escalation_notes = db.Column(db.Text, nullable=True)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'cluster_code': self.cluster_code,
            'appliance_category': self.appliance_category,
            'normalized_symptom': self.normalized_symptom,
            'root_cause_label': self.root_cause_label,
            'primary_fault_party': self.primary_fault_party,
            'oem_part_sku': self.oem_part_sku,
            'claim_count': self.claim_count,
            'affected_bookings': _safe_json(self.affected_bookings_json, []),
            'affected_technicians': _safe_json(self.affected_technicians_json, []),
            'avg_days_since_repair': round(float(self.avg_days_since_repair or 0.0), 2),
            'severity_tier': self.severity_tier,
            'status': self.status,
            'escalation_notes': self.escalation_notes,
            'created_by_user_id': self.created_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class FreeRevisitDispatch(db.Model):
    __tablename__ = 'wc_revisit_dispatches'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    dispatch_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    original_booking_id = db.Column(db.String(32), nullable=False, index=True)
    warranty_claim_id = db.Column(db.String(32), nullable=True, index=True)
    cluster_id = db.Column(
        db.Integer,
        db.ForeignKey('wc_defect_clusters.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    reserve_pool_id = db.Column(
        db.Integer,
        db.ForeignKey('wc_reserve_pools.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    customer_id = db.Column(db.Integer, nullable=False, index=True)
    original_technician_id = db.Column(db.Integer, nullable=False, index=True)
    assigned_technician_id = db.Column(db.Integer, nullable=False, index=True)
    appliance_category = db.Column(db.String(32), nullable=False, index=True)
    symptom = db.Column(db.String(255), nullable=False)
    repair_completed_at = db.Column(db.DateTime, nullable=False)
    claim_filed_at = db.Column(db.DateTime, nullable=False)
    days_since_repair = db.Column(db.Integer, nullable=False)
    scheduled_date = db.Column(db.Date, nullable=False, index=True)
    time_slot = db.Column(db.String(20), nullable=False, default='MORNING')
    inspection_fee_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    labor_fee_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    estimated_revisit_cost_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    fault_party = db.Column(db.String(32), nullable=False, default='TECHNICIAN_WORKMANSHIP')
    tech_liability_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('0.00'))
    oem_liability_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('0.00'))
    reserve_liability_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('100.00'))
    customer_misuse_pct = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal('0.00'))
    dispatch_status = db.Column(db.String(28), nullable=False, default='SCHEDULED', index=True)
    resolution_notes = db.Column(db.Text, nullable=True)
    dispatched_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    chargeback = db.relationship(
        'TechnicianReworkChargeback',
        backref='revisit_dispatch',
        uselist=False,
        cascade='all, delete-orphan',
    )

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'dispatch_code': self.dispatch_code,
            'original_booking_id': self.original_booking_id,
            'warranty_claim_id': self.warranty_claim_id,
            'cluster_id': self.cluster_id,
            'reserve_pool_id': self.reserve_pool_id,
            'customer_id': self.customer_id,
            'original_technician_id': self.original_technician_id,
            'assigned_technician_id': self.assigned_technician_id,
            'appliance_category': self.appliance_category,
            'symptom': self.symptom,
            'repair_completed_at': self.repair_completed_at.isoformat() if self.repair_completed_at else None,
            'claim_filed_at': self.claim_filed_at.isoformat() if self.claim_filed_at else None,
            'days_since_repair': self.days_since_repair,
            'scheduled_date': self.scheduled_date.isoformat() if self.scheduled_date else None,
            'time_slot': self.time_slot,
            'inspection_fee_inr': float(self.inspection_fee_inr or 0),
            'labor_fee_inr': float(self.labor_fee_inr or 0),
            'estimated_revisit_cost_inr': float(self.estimated_revisit_cost_inr or 0),
            'fault_party': self.fault_party,
            'tech_liability_pct': float(self.tech_liability_pct or 0),
            'oem_liability_pct': float(self.oem_liability_pct or 0),
            'reserve_liability_pct': float(self.reserve_liability_pct or 0),
            'customer_misuse_pct': float(self.customer_misuse_pct or 0),
            'dispatch_status': self.dispatch_status,
            'resolution_notes': self.resolution_notes,
            'dispatched_by_user_id': self.dispatched_by_user_id,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'chargeback_id': self.chargeback.id if self.chargeback else None,
        }


class TechnicianReworkChargeback(db.Model):
    __tablename__ = 'wc_rework_chargebacks'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    chargeback_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    revisit_dispatch_id = db.Column(
        db.Integer,
        db.ForeignKey('wc_revisit_dispatches.id', ondelete='CASCADE'),
        unique=True,
        nullable=False,
        index=True,
    )
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    reserve_pool_id = db.Column(
        db.Integer,
        db.ForeignKey('wc_reserve_pools.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    base_rework_cost_inr = db.Column(db.Numeric(10, 2), nullable=False)
    liability_ratio_pct = db.Column(db.Numeric(5, 2), nullable=False)
    chargeback_amount_inr = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(28), nullable=False, default='ASSESSED', index=True)
    rationale = db.Column(db.Text, nullable=False)
    appeal_reason = db.Column(db.Text, nullable=True)
    appealed_at = db.Column(db.DateTime, nullable=True)
    appeal_deadline_at = db.Column(db.DateTime, nullable=False)
    adjudicated_amount_inr = db.Column(db.Numeric(10, 2), nullable=True)
    adjudication_notes = db.Column(db.Text, nullable=True)
    adjudicated_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    adjudicated_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'chargeback_code': self.chargeback_code,
            'revisit_dispatch_id': self.revisit_dispatch_id,
            'technician_id': self.technician_id,
            'reserve_pool_id': self.reserve_pool_id,
            'base_rework_cost_inr': float(self.base_rework_cost_inr or 0),
            'liability_ratio_pct': float(self.liability_ratio_pct or 0),
            'chargeback_amount_inr': float(self.chargeback_amount_inr or 0),
            'status': self.status,
            'rationale': self.rationale,
            'appeal_reason': self.appeal_reason,
            'appealed_at': self.appealed_at.isoformat() if self.appealed_at else None,
            'appeal_deadline_at': self.appeal_deadline_at.isoformat() if self.appeal_deadline_at else None,
            'adjudicated_amount_inr': float(self.adjudicated_amount_inr) if self.adjudicated_amount_inr is not None else None,
            'adjudication_notes': self.adjudication_notes,
            'adjudicated_by_user_id': self.adjudicated_by_user_id,
            'adjudicated_at': self.adjudicated_at.isoformat() if self.adjudicated_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
