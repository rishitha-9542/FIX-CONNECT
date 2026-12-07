"""
FIXCONNECT - Service Catalog v2 REST Blueprint (/api/catalog-v2)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.service_catalog_v2.service import ServiceCatalogV2Service
from backend.domains.service_catalog_v2.validators import CatalogError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

service_catalog_v2_bp = Blueprint(
    'service_catalog_v2',
    __name__,
    url_prefix='/api/catalog-v2',
)


def _handle_cat_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except CatalogError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@service_catalog_v2_bp.route('/overview', methods=['GET'])
@login_required
@_handle_cat_errors
def get_overview():
    return api_success(data=ServiceCatalogV2Service.get_overview())


@service_catalog_v2_bp.route('/packages', methods=['POST'])
@admin_required
@_handle_cat_errors
def create_package():
    payload = request.get_json(silent=True) or {}
    res = ServiceCatalogV2Service.create_package(payload)
    return api_success(data=res, message=f"Package {res['package_code']} added", status_code=201)


@service_catalog_v2_bp.route('/bundles', methods=['POST'])
@admin_required
@_handle_cat_errors
def create_bundle():
    payload = request.get_json(silent=True) or {}
    res = ServiceCatalogV2Service.create_bundle(
        bundle_name=payload.get('bundle_name', ''),
        season_tag=payload.get('season_tag', 'SUMMER'),
        discount_pct=float(payload.get('discount_pct', 15.0)),
        valid_until=payload.get('valid_until', '2026-12-31'),
        items=payload.get('items') or [],
        bundle_code=payload.get('bundle_code', ''),
    )
    return api_success(data=res, message=f"Bundle {res['bundle_code']} published", status_code=201)


@service_catalog_v2_bp.route('/bundles/<int:bundle_id>/book', methods=['POST'])
@login_required
@_handle_cat_errors
def book_bundle(bundle_id):
    payload = request.get_json(silent=True) or {}
    res = ServiceCatalogV2Service.book_bundle(customer_id=int(payload.get('customer_id', 1)), bundle_id=bundle_id)
    return api_success(data=res, message="Seasonal bundle booked", status_code=201)
