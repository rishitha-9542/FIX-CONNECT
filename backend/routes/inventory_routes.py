"""
FIXCONNECT - Spare Parts Inventory Routes (/api/inventory)
Exposes endpoints for catalog browsing, brand/model compatibility verification, and stock reservation.
"""

from flask import Blueprint, request, g
from backend.extensions import db
from backend.models import Booking
from backend.services.inventory_service import InventoryService
from backend.utils.authz import resolve_technician_id
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import roles_required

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
    data = request.get_json() or {}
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

    success, msg = InventoryService.reserve_part(booking_id, part_id, quantity)
    if not success:
        return api_error(message=msg, status_code=400)
    return api_success(message=msg)
