"""
FIXCONNECT - Warehouse Transfers Business Service
"""

import uuid

from backend.domains.warehouse_transfers.models import (
    GatepassDispatchManifest,
    HubStockBalance,
    InterHubTransferOrder,
    TransferReceivingAudit,
)
from backend.domains.warehouse_transfers.validators import (
    WarehouseTransferError,
    validate_transfer_request,
)
from backend.extensions import db


class WarehouseTransfersService:

    @staticmethod
    def get_overview() -> dict:
        balances = HubStockBalance.query.order_by(HubStockBalance.hub_code.asc()).all()
        orders = InterHubTransferOrder.query.order_by(InterHubTransferOrder.id.desc()).limit(50).all()
        return {
            'kpis': {
                'hub_sku_rows': len(balances),
                'low_stock_alerts': sum(1 for b in balances if b.qty_on_hand <= b.reorder_floor),
                'in_transit_orders': sum(1 for o in orders if o.status == 'IN_TRANSIT'),
                'discrepancy_orders': sum(1 for o in orders if o.status == 'DISCREPANCY'),
            },
            'balances': [b.to_dict() for b in balances],
            'transfers': [o.to_dict() for o in orders],
        }

    @staticmethod
    def set_hub_balance(hub_code: str, sku_code: str, qty_on_hand: int, reorder_floor: int = 5) -> dict:
        h = str(hub_code or '').upper().strip()
        s = str(sku_code or '').upper().strip()
        if not h or not s or qty_on_hand < 0:
            raise WarehouseTransferError("Valid hub_code, sku_code, and non-negative qty_on_hand required", 400)
        bal = HubStockBalance.query.filter_by(hub_code=h, sku_code=s).first()
        if not bal:
            bal = HubStockBalance(hub_code=h[:24], sku_code=s[:40], qty_on_hand=int(qty_on_hand), reorder_floor=int(reorder_floor))
            db.session.add(bal)
        else:
            bal.qty_on_hand = int(qty_on_hand)
            bal.reorder_floor = int(reorder_floor)
        db.session.commit()
        return bal.to_dict()

    @staticmethod
    def dispatch_transfer(payload: dict, courier_partner: str = 'Internal Van', vehicle_no: str = 'KA01FC990') -> dict:
        data = validate_transfer_request(payload)
        src_bal = HubStockBalance.query.filter_by(hub_code=data['source_hub_code'], sku_code=data['sku_code']).first()
        if not src_bal or src_bal.qty_on_hand < data['qty_requested']:
            raise WarehouseTransferError("Insufficient stock at source hub", 422)
        src_bal.qty_on_hand -= data['qty_requested']
        order = InterHubTransferOrder(
            transfer_ref=f"WHT-{uuid.uuid4().hex[:10].upper()}",
            source_hub_code=data['source_hub_code'],
            dest_hub_code=data['dest_hub_code'],
            sku_code=data['sku_code'],
            qty_requested=data['qty_requested'],
            status='IN_TRANSIT',
        )
        db.session.add(order)
        db.session.flush()
        gatepass = GatepassDispatchManifest(
            gatepass_no=f"GP-{uuid.uuid4().hex[:8].upper()}",
            transfer_id=order.id,
            courier_partner=str(courier_partner or 'Internal Van')[:64],
            vehicle_no=str(vehicle_no or 'KA01FC990').upper()[:24],
        )
        db.session.add(gatepass)
        db.session.commit()
        return {'transfer': order.to_dict(), 'gatepass': gatepass.to_dict()}

    @staticmethod
    def receive_transfer(transfer_id: int, qty_received: int) -> dict:
        order = db.session.get(InterHubTransferOrder, transfer_id)
        if not order or order.status != 'IN_TRANSIT':
            raise WarehouseTransferError("Transfer order is not in IN_TRANSIT status", 422)
        if qty_received < 0 or qty_received > order.qty_requested:
            raise WarehouseTransferError("qty_received cannot be negative or exceed dispatched qty", 400)
        variance = int(qty_received) - int(order.qty_requested)
        order.status = 'RECEIVED' if variance == 0 else 'DISCREPANCY'

        dst_bal = HubStockBalance.query.filter_by(hub_code=order.dest_hub_code, sku_code=order.sku_code).first()
        if not dst_bal:
            dst_bal = HubStockBalance(hub_code=order.dest_hub_code, sku_code=order.sku_code, qty_on_hand=int(qty_received), reorder_floor=5)
            db.session.add(dst_bal)
        else:
            dst_bal.qty_on_hand += int(qty_received)

        audit = TransferReceivingAudit(
            audit_ref=f"AUD-{uuid.uuid4().hex[:10].upper()}",
            transfer_id=order.id,
            qty_dispatched=order.qty_requested,
            qty_received=int(qty_received),
            variance_qty=variance,
        )
        db.session.add(audit)
        db.session.commit()
        return {'transfer': order.to_dict(), 'audit': audit.to_dict(), 'dest_balance': dst_bal.to_dict()}
