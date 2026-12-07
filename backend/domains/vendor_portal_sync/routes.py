"""
FIXCONNECT - Vendor Portal Sync REST Blueprint (/api/vendor-sync)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.vendor_portal_sync.service import VendorPortalSyncService
from backend.domains.vendor_portal_sync.validators import VendorSyncError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

vendor_portal_sync_bp = Blueprint(
    'vendor_portal_sync',
    __name__,
    url_prefix='/api/vendor-sync',
)


def _handle_vps_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except VendorSyncError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@vendor_portal_sync_bp.route('/overview', methods=['GET'])
@login_required
@_handle_vps_errors
def get_overview():
    return api_success(data=VendorPortalSyncService.get_overview())


@vendor_portal_sync_bp.route('/catalog', methods=['POST'])
@admin_required
@_handle_vps_errors
def upsert_catalog():
    payload = request.get_json(silent=True) or {}
    res = VendorPortalSyncService.upsert_catalog_item(payload)
    return api_success(data=res, message=f"SKU {res['sku_code']} synced", status_code=201)


@vendor_portal_sync_bp.route('/substitutions', methods=['POST'])
@admin_required
@_handle_vps_errors
def create_substitution():
    payload = request.get_json(silent=True) or {}
    res = VendorPortalSyncService.add_substitution_rule(
        primary_sku=payload.get('primary_sku', ''),
        alternate_sku=payload.get('alternate_sku', ''),
        delta_limit_pct=float(payload.get('price_delta_limit_pct', 15.0)),
        auto_approve=bool(payload.get('auto_approve', True)),
    )
    return api_success(data=res, message="Substitution rule saved", status_code=201)


@vendor_portal_sync_bp.route('/reservations', methods=['POST'])
@login_required
@_handle_vps_errors
def reserve_stock():
    payload = request.get_json(silent=True) or {}
    res = VendorPortalSyncService.reserve_stock(
        booking_id=int(payload.get('booking_id', 0)),
        sku_code=payload.get('sku_code', ''),
        qty=int(payload.get('qty', 0)),
    )
    return api_success(data=res, message="Stock reserved", status_code=201)


@vendor_portal_sync_bp.route('/reservations/<int:reservation_id>/release', methods=['POST'])
@login_required
@_handle_vps_errors
def release_stock(reservation_id):
    res = VendorPortalSyncService.release_reservation(reservation_id)
    return api_success(data=res, message="Reservation released back to vendor pool")


@vendor_portal_sync_bp.route('/three-way-match', methods=['POST'])
@admin_required
@_handle_vps_errors
def run_three_way_match():
    payload = request.get_json(silent=True) or {}
    res = VendorPortalSyncService.run_three_way_match(payload)
    return api_success(data=res, message="3-way invoice match audited", status_code=201)
