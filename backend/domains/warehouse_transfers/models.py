"""
FIXCONNECT - Warehouse Transfers ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class HubStockBalance(db.Model):
    __tablename__ = 'wht_hub_inventories'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    hub_code = db.Column(db.String(24), nullable=False, index=True)
    sku_code = db.Column(db.String(40), nullable=False, index=True)
    qty_on_hand = db.Column(db.Integer, nullable=False, default=0)
    reorder_floor = db.Column(db.Integer, nullable=False, default=5)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'hub_code': self.hub_code,
            'sku_code': self.sku_code,
            'qty_on_hand': self.qty_on_hand,
            'reorder_floor': self.reorder_floor,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class InterHubTransferOrder(db.Model):
    __tablename__ = 'wht_transfer_orders'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    transfer_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    source_hub_code = db.Column(db.String(24), nullable=False, index=True)
    dest_hub_code = db.Column(db.String(24), nullable=False, index=True)
    sku_code = db.Column(db.String(40), nullable=False, index=True)
    qty_requested = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(24), nullable=False, default='REQUESTED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'transfer_ref': self.transfer_ref,
            'source_hub_code': self.source_hub_code,
            'dest_hub_code': self.dest_hub_code,
            'sku_code': self.sku_code,
            'qty_requested': self.qty_requested,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class GatepassDispatchManifest(db.Model):
    __tablename__ = 'wht_gatepass_manifests'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    gatepass_no = db.Column(db.String(48), nullable=False, unique=True, index=True)
    transfer_id = db.Column(
        db.Integer,
        db.ForeignKey('wht_transfer_orders.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    courier_partner = db.Column(db.String(64), nullable=False)
    vehicle_no = db.Column(db.String(24), nullable=False)
    dispatched_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'gatepass_no': self.gatepass_no,
            'transfer_id': self.transfer_id,
            'courier_partner': self.courier_partner,
            'vehicle_no': self.vehicle_no,
            'dispatched_at': self.dispatched_at.isoformat() if self.dispatched_at else None,
        }


class TransferReceivingAudit(db.Model):
    __tablename__ = 'wht_receiving_audits'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    audit_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    transfer_id = db.Column(
        db.Integer,
        db.ForeignKey('wht_transfer_orders.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    qty_dispatched = db.Column(db.Integer, nullable=False)
    qty_received = db.Column(db.Integer, nullable=False)
    variance_qty = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'audit_ref': self.audit_ref,
            'transfer_id': self.transfer_id,
            'qty_dispatched': self.qty_dispatched,
            'qty_received': self.qty_received,
            'variance_qty': self.variance_qty,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
