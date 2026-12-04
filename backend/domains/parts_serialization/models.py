"""
FIXCONNECT - Serialized Spare-Part Custody, Van Stock & Quarantine ORM Models
"""

from datetime import datetime, timezone
from decimal import Decimal
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


CUSTODY_HOLDERS = ('WAREHOUSE', 'TECHNICIAN_VAN', 'CUSTOMER_INSTALLED', 'QUARANTINE', 'SCRAPPED')
UNIT_STATUSES = ('IN_DEPOT', 'IN_VAN_STOCK', 'CONSUMED_ON_JOB', 'QUARANTINED', 'RETURNED_TO_VENDOR')
VAN_ALLOC_STATUSES = ('ACTIVE_ON_VAN', 'CONSUMED', 'RETURNED_TO_DEPOT', 'OVERDUE_AUDIT')
CUSTODY_EVENT_TYPES = (
    'MINTED_IN_DEPOT',
    'ISSUED_TO_VAN',
    'SCANNED_VERIFY',
    'INSTALLED_ON_BOOKING',
    'MOVED_TO_QUARANTINE',
    'RETURNED_TO_DEPOT',
)
DEFECT_CATEGORIES = (
    'DOA_FACTORY',
    'TRANSIT_CRUSH',
    'COUNTERFEIT_SUSPECT',
    'EXPIRED_SHELF_LIFE',
    'FIELD_FAILURE',
)
QUARANTINE_DISPOSITIONS = ('PENDING_QC', 'RETURN_TO_OEM_RMA', 'SCRAP_DISPOSED', 'RELEASED_GOOD')
SEVERITY_LEVELS = ('LOW', 'MEDIUM', 'CRITICAL')


class SerializedPartUnit(db.Model):
    __tablename__ = 'parts_serialized_units'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    serial_number = db.Column(db.String(64), unique=True, nullable=False, index=True)
    composite_barcode_text = db.Column(db.String(140), unique=True, nullable=False)
    gtin_14 = db.Column(db.String(20), nullable=False, index=True)
    code128_checksum = db.Column(db.Integer, nullable=False)
    sku = db.Column(db.String(60), nullable=False, index=True)
    part_name = db.Column(db.String(160), nullable=False)
    batch_number = db.Column(db.String(60), nullable=False, index=True)
    warehouse_code = db.Column(db.String(32), nullable=False, default='VJA-HUB-01', index=True)
    custody_holder_type = db.Column(
        db.Enum(*CUSTODY_HOLDERS, name='ps_custody_holders'),
        nullable=False,
        default='WAREHOUSE',
        index=True,
    )
    assigned_technician_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    installed_booking_id = db.Column(db.String(40), nullable=True, index=True)
    warranty_expiry_date = db.Column(db.Date, nullable=True)
    unit_cost = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    status = db.Column(db.Enum(*UNIT_STATUSES, name='ps_unit_statuses'), nullable=False, default='IN_DEPOT', index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    events = db.relationship('PartCustodyEvent', backref='unit', lazy=True, cascade='all, delete-orphan')
    quarantine_holds = db.relationship('QuarantineDefectHold', backref='unit', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'serial_number': self.serial_number,
            'composite_barcode_text': self.composite_barcode_text,
            'gtin_14': self.gtin_14,
            'code128_checksum': self.code128_checksum,
            'sku': self.sku,
            'part_name': self.part_name,
            'batch_number': self.batch_number,
            'warehouse_code': self.warehouse_code,
            'custody_holder_type': self.custody_holder_type,
            'assigned_technician_id': self.assigned_technician_id,
            'installed_booking_id': self.installed_booking_id,
            'warranty_expiry_date': self.warranty_expiry_date.isoformat() if self.warranty_expiry_date else None,
            'unit_cost': float(self.unit_cost or 0),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class VanTrunkAllocation(db.Model):
    __tablename__ = 'parts_van_trunk_allocations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    allocation_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    technician_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    van_code = db.Column(db.String(32), nullable=False)
    serialized_unit_id = db.Column(
        db.Integer,
        db.ForeignKey('parts_serialized_units.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    max_hold_days = db.Column(db.Integer, nullable=False, default=14)
    issued_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    due_return_at = db.Column(db.Date, nullable=False)
    returned_or_consumed_at = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.Enum(*VAN_ALLOC_STATUSES, name='ps_van_alloc_statuses'), nullable=False, default='ACTIVE_ON_VAN', index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'allocation_ref': self.allocation_ref,
            'technician_id': self.technician_id,
            'van_code': self.van_code,
            'serialized_unit_id': self.serialized_unit_id,
            'max_hold_days': self.max_hold_days,
            'issued_at': self.issued_at.isoformat() if self.issued_at else None,
            'due_return_at': self.due_return_at.isoformat() if self.due_return_at else None,
            'returned_or_consumed_at': self.returned_or_consumed_at.isoformat() if self.returned_or_consumed_at else None,
            'status': self.status,
        }


class PartCustodyEvent(db.Model):
    __tablename__ = 'parts_custody_events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    event_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    serialized_unit_id = db.Column(
        db.Integer,
        db.ForeignKey('parts_serialized_units.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    event_type = db.Column(db.Enum(*CUSTODY_EVENT_TYPES, name='ps_custody_event_types'), nullable=False, index=True)
    from_location = db.Column(db.String(64), nullable=False)
    to_location = db.Column(db.String(64), nullable=False)
    actor_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    booking_id = db.Column(db.String(40), nullable=True, index=True)
    notes = db.Column(db.Text, nullable=True)
    recorded_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'event_ref': self.event_ref,
            'serialized_unit_id': self.serialized_unit_id,
            'event_type': self.event_type,
            'from_location': self.from_location,
            'to_location': self.to_location,
            'actor_user_id': self.actor_user_id,
            'booking_id': self.booking_id,
            'notes': self.notes,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }


class QuarantineDefectHold(db.Model):
    __tablename__ = 'parts_quarantine_holds'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    quarantine_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    serialized_unit_id = db.Column(
        db.Integer,
        db.ForeignKey('parts_serialized_units.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    defect_category = db.Column(db.Enum(*DEFECT_CATEGORIES, name='ps_defect_categories'), nullable=False, index=True)
    batch_recall_flag = db.Column(db.Boolean, nullable=False, default=False)
    disposition = db.Column(
        db.Enum(*QUARANTINE_DISPOSITIONS, name='ps_quarantine_dispositions'),
        nullable=False,
        default='PENDING_QC',
        index=True,
    )
    severity = db.Column(db.Enum(*SEVERITY_LEVELS, name='ps_severity_levels'), nullable=False, default='MEDIUM')
    reason_notes = db.Column(db.Text, nullable=True)
    quarantined_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    resolved_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    quarantined_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    resolved_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'quarantine_ref': self.quarantine_ref,
            'serialized_unit_id': self.serialized_unit_id,
            'defect_category': self.defect_category,
            'batch_recall_flag': self.batch_recall_flag,
            'disposition': self.disposition,
            'severity': self.severity,
            'reason_notes': self.reason_notes,
            'quarantined_at': self.quarantined_at.isoformat() if self.quarantined_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
        }
