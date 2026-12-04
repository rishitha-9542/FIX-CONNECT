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
