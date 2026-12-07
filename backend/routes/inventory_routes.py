"""
FIXCONNECT - Spare Parts Inventory, Procurement & Warehouse Transfer Routes (/api/inventory)
Exposes endpoints for catalog browsing, brand/model compatibility verification, stock reservation,
EOQ/ROP procurement optimization, persisted Purchase Orders, and multi-warehouse transfer manifests.
"""

from datetime import datetime
import uuid
from flask import Blueprint, request, g

from backend.extensions import db
from backend.models import Booking
from backend.models.inventory_operations import (
    PurchaseOrder,
    WarehouseTransferManifest,
    SparePartRecord,
    PartReservationRecord,
    InventoryAdjustmentLog,
)  # noqa: F401
from backend.services.inventory_service import InventoryService
from backend.services.inventory_procurement_service import inventory_procurement_service
from backend.services.multi_warehouse_transfer_service import multi_warehouse_transfer_service
from backend.utils.authz import resolve_technician_id
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required, roles_required

inventory_bp = Blueprint('inventory', __name__, url_prefix='/api/inventory')


@inventory_bp.route('/parts', methods=['GET'])
def get_parts():
    category = request.args.get('category')
    brand = request.args.get('brand')
    in_stock = request.args.get('in_stock', 'false').lower() == 'true'
    query = request.args.get('q')

    parts = InventoryService.list_parts(
        category=category,
        brand=brand,
        in_stock_only=in_stock,
        query=query
    )
    return api_success(data=parts)


@inventory_bp.route('/parts/<part_id>', methods=['GET'])
def get_part(part_id):
    part = InventoryService.get_part(part_id)
    if not part:
        return api_error(f"Part '{part_id}' not found", status_code=404)
    return api_success(data=part)


@inventory_bp.route('/parts/<part_id>/compatibility', methods=['GET'])
def check_compatibility(part_id):
    brand = request.args.get('brand', '')
    model = request.args.get('model', '')
    if not brand:
        return api_error("Target brand parameter is required", status_code=400)

    result = InventoryService.check_compatibility(part_id, brand, model)
    return api_success(data=result)


@inventory_bp.route('/reserve', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
def reserve_part():
    data = request.get_json(silent=True) or {}
    booking_id = data.get('booking_id')
    part_id = data.get('part_id')
    try:
        quantity = int(data.get('quantity', 1))
    except (TypeError, ValueError):
        return api_error("Invalid quantity", status_code=400)

    if not booking_id or not part_id:
        return api_error("booking_id and part_id are required", status_code=400)

    booking = db.session.get(Booking, booking_id)
    if booking and g.current_user.role == 'TECHNICIAN':
        tech_id = resolve_technician_id(g.current_user)
        if booking.technician_id != tech_id:
            return api_error("Access forbidden: You are not assigned to this booking.", status_code=403)

    user_id = g.current_user.id if g.current_user else None
    success, msg = InventoryService.reserve_part(booking_id, part_id, quantity, user_id=user_id)
    if not success:
        return api_error(message=msg, status_code=400)
    return api_success(message=msg)


@inventory_bp.route('/parts', methods=['POST'])
@roles_required('ADMIN')
def create_spare_part():
    """Admin creation of a persistent spare part SKU in catalog."""
    data = request.get_json(silent=True) or {}
    ok, res = InventoryService.create_part(data)
    if not ok:
        status_code = 409 if 'already exists' in str(res).lower() else 400
        return api_error(res, status_code=status_code)
    return api_success(data=res, message="Spare part added to catalog.", status_code=201)


@inventory_bp.route('/parts/<part_id>/adjust', methods=['POST'])
@roles_required('ADMIN')
def adjust_part_stock(part_id):
    """Adjusts inventory stock quantity and appends an immutable audit log entry."""
    data = request.get_json(silent=True) or {}
    try:
        delta = int(data.get('delta_quantity'))
    except (TypeError, ValueError):
        return api_error("delta_quantity must be a non-zero integer.", status_code=400)
    if delta == 0:
        return api_error("delta_quantity cannot be zero.", status_code=400)

    reason = str(data.get('reason') or 'Manual admin stock adjustment').strip()
    actor_uid = g.current_user.id if g.current_user else None
    ok, res = InventoryService.adjust_stock(part_id, delta, reason, actor_user_id=actor_uid)
    if not ok:
        status_code = 404 if 'not found' in str(res).lower() else 400
        return api_error(res, status_code=status_code)
    return api_success(data=res, message="Inventory stock adjusted.")


@inventory_bp.route('/reservations/<booking_id>', methods=['GET'])
@login_required
def list_booking_part_reservations(booking_id):
    """Returns persisted spare-part reservations associated with a booking."""
    reservations = InventoryService.get_booking_reservations(booking_id)
    return api_success(data=reservations)


@inventory_bp.route('/reservations/<part_id>/release', methods=['POST'])
@login_required
def release_reserved_part(part_id):
    """Releases a reserved part back to catalog stock and records an audit entry."""
    data = request.get_json(silent=True) or {}
    booking_id = str(data.get('booking_id') or '').strip()
    if not booking_id:
        return api_error("booking_id is required.", status_code=400)
    actor_uid = g.current_user.id if g.current_user else None
    ok, msg = InventoryService.release_part_reservation(booking_id, part_id, user_id=actor_uid)
    if not ok:
        return api_error(msg, status_code=404)
    return api_success(message=msg)


# ---------------------------------------------------------------------------
# Admin Procurement & EOQ Optimization Endpoints
# ---------------------------------------------------------------------------

@inventory_bp.route('/procurement/summary', methods=['GET'])
@roles_required('ADMIN')
def get_procurement_summary():
    """Returns admin procurement KPIs, distributors, low-stock count, and catalog stock value."""
    parts = InventoryService.list_parts()
    low_stock_parts = InventoryService.get_low_stock_parts()
    total_stock_value = round(
        sum(float(p.get('base_price', 0.0)) * int(p.get('stock_quantity', 0)) for p in parts),
        2,
    )
    summary = inventory_procurement_service.get_procurement_summary()
    summary.update({
        'low_stock_skus_count': len(low_stock_parts),
        'low_stock_skus': low_stock_parts,
        'total_catalog_skus': len(parts),
        'total_stock_value_inr': total_stock_value,
    })
    return api_success(data=summary)


@inventory_bp.route('/procurement/eoq', methods=['POST'])
@roles_required('ADMIN')
def calculate_eoq():
    """Calculates Wilson-Harris Economic Order Quantity (EOQ) & optional Reorder Point."""
    data = request.get_json(silent=True) or {}
    try:
        annual_demand = float(data.get('annual_demand_units'))
        order_cost = float(data.get('ordering_cost_per_po'))
        holding_cost = float(data.get('annual_holding_cost_per_unit'))
    except (TypeError, ValueError):
        return api_error("annual_demand_units, ordering_cost_per_po, and annual_holding_cost_per_unit are required numbers.", status_code=400)

    eoq_result = inventory_procurement_service.calculate_economic_order_quantity(
        annual_demand_units=annual_demand,
        ordering_cost_per_po=order_cost,
        annual_holding_cost_per_unit=holding_cost,
    )
    if eoq_result.get('error'):
        return api_error(eoq_result['error'], status_code=400)

    if data.get('daily_usage_units') is not None and data.get('lead_time_days') is not None:
        try:
            daily_usage = float(data['daily_usage_units'])
            lead_days = int(data['lead_time_days'])
            if daily_usage <= 0 or lead_days <= 0:
                return api_error("daily_usage_units and lead_time_days must be positive.", status_code=400)
            rop = inventory_procurement_service.calculate_reorder_point_with_safety_stock(
                daily_usage_units=daily_usage,
                lead_time_days=lead_days,
            )
            eoq_result['reorder_point'] = rop
        except (TypeError, ValueError):
            return api_error("daily_usage_units and lead_time_days must be valid numbers.", status_code=400)

    return api_success(data=eoq_result)


@inventory_bp.route('/procurement/quotes/evaluate', methods=['POST'])
@roles_required('ADMIN')
def evaluate_vendor_quotes():
    """Evaluates and ranks distributor quotations for a spare part SKU."""
    data = request.get_json(silent=True) or {}
    sku = str(data.get('sku') or '').strip()
    quotes = data.get('vendor_quotes')
    try:
        req_qty = int(data.get('required_quantity') or 0)
    except (TypeError, ValueError):
        return api_error("required_quantity must be a positive integer.", status_code=400)

    if not sku or req_qty <= 0 or not isinstance(quotes, list) or not quotes:
        return api_error("sku, positive required_quantity, and non-empty vendor_quotes list are required.", status_code=400)

    result = inventory_procurement_service.evaluate_distributor_quotations(
        sku=sku,
        required_quantity=req_qty,
        vendor_quotes=quotes,
    )
    return api_success(data=result)


@inventory_bp.route('/procurement/orders', methods=['GET'])
@roles_required('ADMIN')
def list_purchase_orders():
    """Lists all persisted procurement Purchase Orders ordered newest-first."""
    orders = inventory_procurement_service.list_purchase_orders()
    return api_success(data=orders)


@inventory_bp.route('/procurement/orders', methods=['POST'])
@roles_required('ADMIN')
def create_purchase_order():
    """Creates and persists a new Purchase Order with 18% GST and audit trail."""
    data = request.get_json(silent=True) or {}
    distributor_id = str(data.get('distributor_id') or '').strip()
    line_items = data.get('line_items')
    destination_hub = str(data.get('destination_hub') or 'Auto Nagar Central Hub').strip()

    if not distributor_id:
        return api_error("distributor_id is required.", status_code=400)
    known_distributors = {d['id'] for d in inventory_procurement_service.APPROVED_DISTRIBUTORS}
    if distributor_id not in known_distributors:
        return api_error(f"Unknown approved distributor '{distributor_id}'.", status_code=400)
    if not isinstance(line_items, list) or not line_items:
        return api_error("line_items must be a non-empty list.", status_code=400)

    sanitized_items = []
    for item in line_items:
        if not isinstance(item, dict):
            return api_error("Each line item must be an object.", status_code=400)
        sku = str(item.get('sku') or '').strip()
        desc = str(item.get('description') or sku).strip()
        try:
            qty = int(item.get('quantity') or 0)
            unit_rate = float(item.get('unit_rate') or 0.0)
        except (TypeError, ValueError):
            return api_error("Line item quantity and unit_rate must be numeric.", status_code=400)
        if not sku or qty <= 0 or unit_rate <= 0:
            return api_error("Each line item requires sku, positive quantity, and positive unit_rate.", status_code=400)
        sanitized_items.append({
            'sku': sku,
            'description': desc,
            'quantity': qty,
            'unit_rate': unit_rate,
        })

    po_number = str(data.get('po_number') or '').strip()
    if not po_number:
        stamp = datetime.utcnow().strftime('%Y%m%d')
        po_number = f"PO-VJA-{stamp}-{uuid.uuid4().hex[:6].upper()}"

    if db.session.get(PurchaseOrder, po_number) is not None:
        return api_error(f"Purchase order '{po_number}' already exists.", status_code=409)

    po_record = inventory_procurement_service.create_purchase_order(
        po_number=po_number,
        distributor_id=distributor_id,
        line_items=sanitized_items,
        destination_hub=destination_hub,
    )
    row = db.session.get(PurchaseOrder, po_number)
    if row is not None and g.current_user:
        row.created_by_user_id = g.current_user.id
        db.session.commit()

    return api_success(data=po_record, message=f"Purchase order {po_number} created.", status_code=201)


@inventory_bp.route('/procurement/orders/<po_number>/status', methods=['POST'])
@roles_required('ADMIN')
def advance_purchase_order_status(po_number):
    """Advances a persisted Purchase Order through its compliance lifecycle."""
    data = request.get_json(silent=True) or {}
    new_status = str(data.get('new_status') or data.get('status') or '').strip().upper()
    if not new_status:
        return api_error("new_status is required.", status_code=400)

    actor = g.current_user.email if g.current_user else 'Admin'
    res = inventory_procurement_service.advance_po_status(po_number, new_status, actor=actor)
    if not res.get('success'):
        status_code = 404 if 'not found' in res.get('error', '').lower() else 400
        return api_error(res.get('error', 'Failed to advance PO status'), status_code=status_code)

    return api_success(data=res, message=f"PO {po_number} moved to {new_status}.")


# ---------------------------------------------------------------------------
# Admin Multi-Warehouse Stock Transfer Manifest Endpoints
# ---------------------------------------------------------------------------

@inventory_bp.route('/transfers/warehouses', methods=['GET'])
@roles_required('ADMIN')
def list_warehouses():
    """Returns authorized FixConnect regional warehouse nodes."""
    nodes = list(multi_warehouse_transfer_service.WAREHOUSE_NODES.values())
    return api_success(data=nodes)


@inventory_bp.route('/transfers', methods=['GET'])
@roles_required('ADMIN')
def list_transfer_manifests():
    """Lists all persisted inter-warehouse stock transfer manifests."""
    manifests = multi_warehouse_transfer_service.list_manifests()
    return api_success(data=manifests)


@inventory_bp.route('/transfers', methods=['POST'])
@roles_required('ADMIN')
def create_transfer_manifest():
    """Creates (and optionally immediately dispatches) an inter-warehouse stock transfer manifest."""
    data = request.get_json(silent=True) or {}
    source_wh = str(data.get('source_wh_id') or data.get('source_warehouse_id') or '').strip()
    target_wh = str(data.get('target_wh_id') or data.get('target_warehouse_id') or '').strip()
    carrier = str(data.get('carrier') or 'FixConnect Internal Van').strip()
    auto_dispatch = bool(data.get('auto_dispatch', False))
    items = data.get('items')

    if not source_wh or not target_wh:
        return api_error("source_wh_id and target_wh_id are required.", status_code=400)
    if not isinstance(items, list) or not items:
        return api_error("items must be a non-empty list.", status_code=400)

    sanitized_items = []
    for entry in items:
        if not isinstance(entry, dict):
            return api_error("Each manifest item must be an object.", status_code=400)
        sku = str(entry.get('sku') or '').strip()
        desc = str(entry.get('description') or entry.get('name') or sku).strip()
        try:
            qty = int(entry.get('quantity') or entry.get('qty') or 0)
            unit_val = float(entry.get('unit_value_inr') or entry.get('unit_rate') or 0.0)
        except (TypeError, ValueError):
            return api_error("Item quantity and unit_value_inr must be numeric.", status_code=400)
        if not sku or qty <= 0 or unit_val < 0:
            return api_error("Each item requires sku, positive quantity, and non-negative unit_value_inr.", status_code=400)
        sanitized_items.append({
            'sku': sku,
            'description': desc,
            'quantity': qty,
            'unit_value_inr': unit_val,
        })

    manifest_id = str(data.get('manifest_id') or '').strip()
    if not manifest_id:
        stamp = datetime.utcnow().strftime('%Y%m%d')
        manifest_id = f"TRF-VJA-{stamp}-{uuid.uuid4().hex[:6].upper()}"

    if db.session.get(WarehouseTransferManifest, manifest_id) is not None:
        return api_error(f"Manifest '{manifest_id}' already exists.", status_code=409)

    res = multi_warehouse_transfer_service.create_transfer_manifest(
        manifest_id=manifest_id,
        source_wh_id=source_wh,
        target_wh_id=target_wh,
        items=sanitized_items,
        courier_or_driver_name=carrier,
    )
    if not res.get('success'):
        return api_error(res.get('error', 'Failed to create transfer manifest'), status_code=400)

    row = db.session.get(WarehouseTransferManifest, manifest_id)
    if row is not None and g.current_user:
        row.created_by_user_id = g.current_user.id
        db.session.commit()

    if auto_dispatch:
        disp = multi_warehouse_transfer_service.dispatch_manifest(manifest_id)
        if not disp.get('success'):
            return api_error(disp.get('error', 'Manifest created but dispatch failed'), status_code=400)
        res['manifest']['status'] = disp['status']
        res['manifest']['dispatched_at'] = disp['dispatched_at']

    return api_success(data=res['manifest'], message=f"Transfer manifest {manifest_id} created.", status_code=201)


@inventory_bp.route('/transfers/<manifest_id>/dispatch', methods=['POST'])
@roles_required('ADMIN')
def dispatch_transfer_manifest(manifest_id):
    """Dispatches a REQUESTED transfer manifest into IN_TRANSIT state."""
    res = multi_warehouse_transfer_service.dispatch_manifest(manifest_id)
    if not res.get('success'):
        status_code = 404 if 'not found' in res.get('error', '').lower() else 400
        return api_error(res.get('error', 'Failed to dispatch manifest'), status_code=status_code)
    return api_success(data=res, message=f"Manifest {manifest_id} dispatched.")


@inventory_bp.route('/transfers/<manifest_id>/receive', methods=['POST'])
@roles_required('ADMIN')
def receive_transfer_manifest(manifest_id):
    """Receives and reconciles an IN_TRANSIT transfer manifest, recording any transit losses."""
    data = request.get_json(silent=True) or {}
    received_items = data.get('received_items') or []
    losses = data.get('damaged_or_lost_items') or []
    if not isinstance(received_items, list) or not isinstance(losses, list):
        return api_error("received_items and damaged_or_lost_items must be lists.", status_code=400)

    res = multi_warehouse_transfer_service.receive_and_reconcile_manifest(
        manifest_id=manifest_id,
        received_items=received_items,
        damaged_or_lost_items=losses,
    )
    if not res.get('success'):
        status_code = 404 if 'not found' in res.get('error', '').lower() else 400
        return api_error(res.get('error', 'Failed to reconcile manifest'), status_code=status_code)
    return api_success(data=res, message=f"Manifest {manifest_id} reconciled ({res['status']}).")


@inventory_bp.route('/procurement/low-stock', methods=['GET'])
@roles_required('ADMIN')
def get_low_stock_alerts():
    """Lists spare parts at or below their Reorder Point (ROP) threshold."""
    threshold = request.args.get('threshold', type=int)
    low_stock = InventoryService.get_low_stock_parts(threshold_override=threshold)
    return api_success(data={
        'low_stock_count': len(low_stock),
        'parts': low_stock,
    })


@inventory_bp.route('/procurement/reorder-po', methods=['POST'])
@roles_required('ADMIN')
def create_reorder_po_from_low_stock():
    """Converts low-stock part IDs (or all low-stock parts) into a persisted 18% GST Purchase Order."""
    data = request.get_json(silent=True) or {}
    part_ids = data.get('part_ids')
    distributor_id = str(data.get('distributor_id') or 'DIST_VJA_01').strip()
    reorder_qty = int(data.get('reorder_quantity') or 25)
    destination_hub = str(data.get('destination_hub') or 'Auto Nagar Central Hub').strip()

    if reorder_qty <= 0:
        return api_error("reorder_quantity must be positive.", status_code=400)

    known_dist = {d['id'] for d in inventory_procurement_service.APPROVED_DISTRIBUTORS}
    if distributor_id not in known_dist:
        return api_error(f"Unknown distributor '{distributor_id}'.", status_code=400)

    low_parts = InventoryService.get_low_stock_parts()
    if isinstance(part_ids, list) and part_ids:
        target_set = {str(pid).strip() for pid in part_ids}
        selected = [p for p in InventoryService.list_parts() if p['part_id'] in target_set]
    else:
        selected = low_parts

    if not selected:
        return api_error("No low-stock or selected spare parts available to reorder.", status_code=400)

    line_items = [
        {
            'sku': p['sku'],
            'description': p['name'],
            'quantity': reorder_qty,
            'unit_rate': float(p['base_price']),
        }
        for p in selected
    ]
    stamp = datetime.utcnow().strftime('%Y%m%d')
    po_number = f"PO-ROP-{stamp}-{uuid.uuid4().hex[:6].upper()}"
    po = inventory_procurement_service.create_purchase_order(
        po_number=po_number,
        distributor_id=distributor_id,
        line_items=line_items,
        destination_hub=destination_hub,
    )
    row = db.session.get(PurchaseOrder, po_number)
    if row is not None and g.current_user:
        row.created_by_user_id = g.current_user.id
        db.session.commit()

    return api_success(data=po, message=f"Reorder PO {po_number} issued for {len(line_items)} SKU(s).", status_code=201)
