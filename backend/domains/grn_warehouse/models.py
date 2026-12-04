"""
FIXCONNECT - GRN Receiving, Dock QC Inspection, Warehouse Bin & Variance Claim ORM Models
"""

from datetime import datetime, timezone
from decimal import Decimal
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


BIN_ZONES = ('BULK_PALLET', 'SMALL_PARTS_SHELF', 'ESD_SENSITIVE', 'COLD_STORAGE', 'QUARANTINE_CAGE')
GRN_STATUSES = ('DOCK_RECEIVED', 'QC_SAMPLING', 'PUTAWAY_PARTIAL', 'COMPLETED_PUTAWAY', 'REJECTED_LOT')
LOT_VERDICTS = ('PASS_ACCEPT_ALL', 'CONDITIONAL_SORT', 'FAIL_REJECT_LOT')
VARIANCE_TYPES = ('SHORTAGE', 'TRANSIT_DAMAGE', 'WRONG_SKU', 'QUALITY_REJECTION')
VARIANCE_STATUSES = ('RAISED', 'VENDOR_ACKNOWLEDGED', 'CREDIT_SETTLED', 'DISPUTED')


class WarehouseBinSlot(db.Model):
    __tablename__ = 'wh_bin_slots'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    bin_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    warehouse_code = db.Column(db.String(32), nullable=False, default='VJA-HUB-01', index=True)
    zone_type = db.Column(db.Enum(*BIN_ZONES, name='wh_bin_zones'), nullable=False, index=True)
    aisle = db.Column(db.String(16), nullable=False)
    rack_level = db.Column(db.String(16), nullable=False)
    capacity_units = db.Column(db.Integer, nullable=False, default=100)
    occupied_units = db.Column(db.Integer, nullable=False, default=0)
    active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'bin_code': self.bin_code,
            'warehouse_code': self.warehouse_code,
            'zone_type': self.zone_type,
            'aisle': self.aisle,
            'rack_level': self.rack_level,
            'capacity_units': self.capacity_units,
            'occupied_units': self.occupied_units,
            'available_units': max(0, self.capacity_units - self.occupied_units),
            'active': self.active,
        }


class GoodsReceiptNote(db.Model):
    __tablename__ = 'wh_goods_receipt_notes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    grn_number = db.Column(db.String(48), unique=True, nullable=False, index=True)
    po_reference = db.Column(db.String(48), nullable=False, index=True)
    vendor_name = db.Column(db.String(120), nullable=False, index=True)
    invoice_number = db.Column(db.String(64), nullable=False)
    sku = db.Column(db.String(60), nullable=False, index=True)
    part_description = db.Column(db.String(180), nullable=False)
    expected_qty = db.Column(db.Integer, nullable=False)
    received_qty = db.Column(db.Integer, nullable=False)
    accepted_qty = db.Column(db.Integer, nullable=False, default=0)
    rejected_qty = db.Column(db.Integer, nullable=False, default=0)
    unit_cost = db.Column(db.Numeric(10, 2), nullable=False)
    warehouse_code = db.Column(db.String(32), nullable=False, default='VJA-HUB-01')
    status = db.Column(db.Enum(*GRN_STATUSES, name='wh_grn_statuses'), nullable=False, default='DOCK_RECEIVED', index=True)
    received_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    received_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    completed_at = db.Column(db.DateTime, nullable=True)

    qc_inspections = db.relationship('DockQCInspection', backref='grn', lazy=True, cascade='all, delete-orphan')
    variance_claims = db.relationship('ReceiptVarianceClaim', backref='grn', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'grn_number': self.grn_number,
            'po_reference': self.po_reference,
            'vendor_name': self.vendor_name,
            'invoice_number': self.invoice_number,
            'sku': self.sku,
            'part_description': self.part_description,
            'expected_qty': self.expected_qty,
            'received_qty': self.received_qty,
            'accepted_qty': self.accepted_qty,
            'rejected_qty': self.rejected_qty,
            'unit_cost': float(self.unit_cost),
            'warehouse_code': self.warehouse_code,
            'status': self.status,
            'received_at': self.received_at.isoformat() if self.received_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
        }


class DockQCInspection(db.Model):
    __tablename__ = 'wh_dock_qc_inspections'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    inspection_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    grn_id = db.Column(
        db.Integer,
        db.ForeignKey('wh_goods_receipt_notes.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    sample_size = db.Column(db.Integer, nullable=False)
    defects_found = db.Column(db.Integer, nullable=False, default=0)
    aql_threshold_pct = db.Column(db.Float, nullable=False, default=2.5)
    defect_rate_pct = db.Column(db.Float, nullable=False, default=0.0)
    lot_verdict = db.Column(db.Enum(*LOT_VERDICTS, name='wh_lot_verdicts'), nullable=False)
    inspector_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    target_bin_id = db.Column(db.Integer, db.ForeignKey('wh_bin_slots.id', ondelete='SET NULL'), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    inspected_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'inspection_ref': self.inspection_ref,
            'grn_id': self.grn_id,
            'sample_size': self.sample_size,
            'defects_found': self.defects_found,
            'aql_threshold_pct': self.aql_threshold_pct,
            'defect_rate_pct': self.defect_rate_pct,
            'lot_verdict': self.lot_verdict,
            'target_bin_id': self.target_bin_id,
            'notes': self.notes,
            'inspected_at': self.inspected_at.isoformat() if self.inspected_at else None,
        }


class ReceiptVarianceClaim(db.Model):
    __tablename__ = 'wh_receipt_variance_claims'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    claim_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    grn_id = db.Column(
        db.Integer,
        db.ForeignKey('wh_goods_receipt_notes.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    variance_type = db.Column(db.Enum(*VARIANCE_TYPES, name='wh_variance_types'), nullable=False, index=True)
    discrepancy_qty = db.Column(db.Integer, nullable=False)
    claim_amount = db.Column(db.Numeric(12, 2), nullable=False)
    status = db.Column(db.Enum(*VARIANCE_STATUSES, name='wh_variance_statuses'), nullable=False, default='RAISED', index=True)
    raised_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    raised_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    settled_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'claim_ref': self.claim_ref,
            'grn_id': self.grn_id,
            'variance_type': self.variance_type,
            'discrepancy_qty': self.discrepancy_qty,
            'claim_amount': float(self.claim_amount),
            'status': self.status,
            'raised_at': self.raised_at.isoformat() if self.raised_at else None,
            'settled_at': self.settled_at.isoformat() if self.settled_at else None,
        }
