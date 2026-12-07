"""
FIXCONNECT - Inventory Procurement & Multi-Warehouse Stock Transfer ORM Models
Persists Purchase Orders (POs) with GST/audit trails and Inter-Warehouse Stock
Transfer Manifests with dispatch, reconciliation, and transit-loss logs.
"""

import json
from datetime import datetime
from backend.extensions import db


class PurchaseOrder(db.Model):
    __tablename__ = 'purchase_orders'

    po_number = db.Column(db.String(60), primary_key=True)
    distributor_id = db.Column(db.String(40), nullable=False, index=True)
    distributor_name = db.Column(db.String(150), nullable=False)
    destination_hub = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(40), default='ISSUED', nullable=False, index=True)
    items_json = db.Column(db.Text, nullable=False, default='[]')
    subtotal = db.Column(db.Numeric(12, 2), nullable=False, default=0.00)
    gst_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0.00)
    grand_total = db.Column(db.Numeric(12, 2), nullable=False, default=0.00)
    audit_trail_json = db.Column(db.Text, nullable=False, default='[]')
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'po_number': self.po_number,
            'distributor_id': self.distributor_id,
            'distributor_name': self.distributor_name,
            'destination_hub': self.destination_hub,
            'status': self.status,
            'items': json.loads(self.items_json or '[]'),
            'subtotal': float(self.subtotal or 0.0),
            'gst_amount': float(self.gst_amount or 0.0),
            'grand_total': float(self.grand_total or 0.0),
            'audit_trail': json.loads(self.audit_trail_json or '[]'),
            'created_by_user_id': self.created_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class WarehouseTransferManifest(db.Model):
    __tablename__ = 'warehouse_transfer_manifests'

    manifest_id = db.Column(db.String(60), primary_key=True)
    source_warehouse_id = db.Column(db.String(40), nullable=False, index=True)
    source_warehouse_name = db.Column(db.String(150), nullable=False)
    target_warehouse_id = db.Column(db.String(40), nullable=False, index=True)
    target_warehouse_name = db.Column(db.String(150), nullable=False)
    status = db.Column(db.String(40), default='REQUESTED', nullable=False, index=True)
    carrier = db.Column(db.String(150), nullable=False, default='FixConnect Internal Van')
    items_json = db.Column(db.Text, nullable=False, default='[]')
    total_quantity = db.Column(db.Integer, nullable=False, default=0)
    total_value_inr = db.Column(db.Numeric(12, 2), nullable=False, default=0.00)
    transit_losses_json = db.Column(db.Text, nullable=False, default='[]')
    dispatched_at = db.Column(db.String(64))
    received_at = db.Column(db.String(64))
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'manifest_id': self.manifest_id,
            'source_warehouse_id': self.source_warehouse_id,
            'source_warehouse': self.source_warehouse_name,
            'target_warehouse_id': self.target_warehouse_id,
            'target_warehouse': self.target_warehouse_name,
            'status': self.status,
            'carrier': self.carrier,
            'items': json.loads(self.items_json or '[]'),
            'total_quantity': int(self.total_quantity or 0),
            'total_value_inr': float(self.total_value_inr or 0.0),
            'transit_losses': json.loads(self.transit_losses_json or '[]'),
            'dispatched_at': self.dispatched_at,
            'received_at': self.received_at,
            'created_by_user_id': self.created_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class SparePartRecord(db.Model):
    __tablename__ = 'spare_parts'

    part_id = db.Column(db.String(40), primary_key=True)
    name = db.Column(db.String(180), nullable=False)
    category = db.Column(db.String(80), nullable=False, index=True)
    sku = db.Column(db.String(80), unique=True, nullable=False, index=True)
    base_price = db.Column(db.Numeric(10, 2), nullable=False)
    gst_percent = db.Column(db.Numeric(5, 2), nullable=False, default=18.0)
    warranty_days = db.Column(db.Integer, nullable=False, default=90)
    stock_quantity = db.Column(db.Integer, nullable=False, default=0)
    reorder_threshold = db.Column(db.Integer, nullable=False, default=10)
    compatible_brands_json = db.Column(db.Text, nullable=False, default='[]')
    compatible_models_json = db.Column(db.Text, nullable=False, default='[]')
    is_oem_certified = db.Column(db.Boolean, nullable=False, default=True)
    description = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        base = float(self.base_price or 0.0)
        gst_pct = float(self.gst_percent or 18.0)
        gst_amt = round(base * (gst_pct / 100.0), 2)
        stock = int(self.stock_quantity or 0)
        reorder = int(self.reorder_threshold or 10)
        return {
            'part_id': self.part_id,
            'name': self.name,
            'category': self.category,
            'sku': self.sku,
            'base_price': base,
            'gst_percent': gst_pct,
            'gst_amount': gst_amt,
            'total_price': round(base + gst_amt, 2),
            'warranty_days': int(self.warranty_days or 90),
            'stock_quantity': stock,
            'reorder_threshold': reorder,
            'in_stock': stock > 0,
            'low_stock': stock <= reorder,
            'compatible_brands': json.loads(self.compatible_brands_json or '[]'),
            'compatible_models': json.loads(self.compatible_models_json or '[]'),
            'is_oem_certified': bool(self.is_oem_certified),
            'description': self.description or '',
        }


class PartReservationRecord(db.Model):
    __tablename__ = 'part_reservations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    booking_id = db.Column(db.String(40), nullable=False, index=True)
    part_id = db.Column(db.String(40), db.ForeignKey('spare_parts.part_id', ondelete='CASCADE'), nullable=False, index=True)
    part_name = db.Column(db.String(180), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(30), nullable=False, default='RESERVED', index=True)
    reserved_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'booking_id': self.booking_id,
            'part_id': self.part_id,
            'name': self.part_name,
            'quantity': int(self.quantity or 1),
            'unit_price': float(self.unit_price or 0.0),
            'status': self.status,
            'reserved_by_user_id': self.reserved_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class InventoryAdjustmentLog(db.Model):
    __tablename__ = 'inventory_adjustment_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    part_id = db.Column(db.String(40), db.ForeignKey('spare_parts.part_id', ondelete='CASCADE'), nullable=False, index=True)
    delta_quantity = db.Column(db.Integer, nullable=False)
    previous_quantity = db.Column(db.Integer, nullable=False)
    new_quantity = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(255), nullable=False)
    actor_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'part_id': self.part_id,
            'delta_quantity': self.delta_quantity,
            'previous_quantity': self.previous_quantity,
            'new_quantity': self.new_quantity,
            'reason': self.reason,
            'actor_user_id': self.actor_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
