"""
FIXCONNECT - Multi-Option Quote Negotiation & Revision Ledger REST Blueprint (/api/quote-negotiation)
Provides 14 role-protected endpoints covering multi-tier quote bundles, OEM vs Aftermarket vs Eco-Refurbished
comparison, counter-offer margin feasibility & negotiation rounds, final tier lock, INR 199 inspection-only
deferral protection, immutable revision timeline, and admin margin leakage analytics.
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.quote_negotiation.service import QuoteNegotiationService
from backend.domains.quote_negotiation.validators import QuoteNegotiationError
from backend.middleware.auth_middleware import admin_required, login_required, roles_required
from backend.utils.response import api_error, api_success

quote_negotiation_bp = Blueprint(
    'quote_negotiation',
    __name__,
    url_prefix='/api/quote-negotiation',
)


def _handle_quote_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except QuoteNegotiationError as exc:
            return api_error(exc.message, errors=exc.errors, status_code=exc.status_code)
    return wrapper


@quote_negotiation_bp.route('/bundles', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_quote_errors
def create_bundle():
    payload = request.get_json(silent=True) or {}
    bundle = QuoteNegotiationService.create_bundle(g.current_user, payload)
    return api_success(
        data=bundle,
        message=f"Multi-tier quote bundle {bundle['bundle_ref']} created",
        status_code=201,
    )


@quote_negotiation_bp.route('/bundles', methods=['GET'])
@login_required
@_handle_quote_errors
def list_bundles():
    rows = QuoteNegotiationService.list_bundles(
        g.current_user,
        booking_id=request.args.get('booking_id'),
        status=request.args.get('status'),
    )
    return api_success(data={'bundles': rows, 'count': len(rows)})


@quote_negotiation_bp.route('/bundles/<int:bundle_id>', methods=['GET'])
@login_required
@_handle_quote_errors
def get_bundle(bundle_id: int):
    bundle = QuoteNegotiationService.get_bundle(g.current_user, bundle_id)
    return api_success(data=bundle)


@quote_negotiation_bp.route('/bundles/by-booking/<booking_id>', methods=['GET'])
@login_required
@_handle_quote_errors
def get_bundle_by_booking(booking_id: str):
    bundle = QuoteNegotiationService.get_bundle_by_booking(g.current_user, booking_id)
    return api_success(data=bundle)


@quote_negotiation_bp.route('/bundles/<int:bundle_id>/compare', methods=['GET'])
@login_required
@_handle_quote_errors
def compare_bundle(bundle_id: int):
    comparison = QuoteNegotiationService.compare_bundle_tiers(g.current_user, bundle_id)
    return api_success(data=comparison)


@quote_negotiation_bp.route('/bundles/<int:bundle_id>/tiers/<int:tier_id>/counter-offer/preview', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_quote_errors
def preview_counter_offer(bundle_id: int, tier_id: int):
    payload = request.get_json(silent=True) or {}
    res = QuoteNegotiationService.preview_counter_offer(g.current_user, bundle_id, tier_id, payload)
    return api_success(data=res)


@quote_negotiation_bp.route('/bundles/<int:bundle_id>/tiers/<int:tier_id>/counter-offer', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_quote_errors
def submit_counter_offer(bundle_id: int, tier_id: int):
    payload = request.get_json(silent=True) or {}
    offer = QuoteNegotiationService.submit_counter_offer(g.current_user, bundle_id, tier_id, payload)
    return api_success(
        data=offer,
        message=f"Counter-offer {offer['offer_ref']} submitted",
        status_code=201,
    )


@quote_negotiation_bp.route('/bundles/<int:bundle_id>/counter-offers', methods=['GET'])
@login_required
@_handle_quote_errors
def list_counter_offers(bundle_id: int):
    rows = QuoteNegotiationService.list_counter_offers(g.current_user, bundle_id)
    return api_success(data={'counter_offers': rows, 'count': len(rows)})


@quote_negotiation_bp.route('/counter-offers/<int:offer_id>/respond', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_quote_errors
def respond_to_counter_offer(offer_id: int):
    payload = request.get_json(silent=True) or {}
    res = QuoteNegotiationService.respond_to_counter_offer(g.current_user, offer_id, payload)
    return api_success(data=res, message=f"Counter-offer updated: {res['offer']['status']}")


@quote_negotiation_bp.route('/bundles/<int:bundle_id>/lock', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_quote_errors
def lock_bundle_tier(bundle_id: int):
    payload = request.get_json(silent=True) or {}
    res = QuoteNegotiationService.lock_tier(g.current_user, bundle_id, payload)
    return api_success(
        data=res,
        message=f"Quote locked on tier {res['locked_tier']['tier_code']}",
    )


@quote_negotiation_bp.route('/bundles/<int:bundle_id>/defer', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_quote_errors
def defer_bundle(bundle_id: int):
    payload = request.get_json(silent=True) or {}
    res = QuoteNegotiationService.defer_or_reject_bundle(g.current_user, bundle_id, payload)
    return api_success(
        data=res,
        message="Repair deferred with INR 199.00 doorstep inspection fee protection",
    )


@quote_negotiation_bp.route('/bundles/<int:bundle_id>/revisions', methods=['GET'])
@login_required
@_handle_quote_errors
def get_revision_timeline(bundle_id: int):
    res = QuoteNegotiationService.get_revision_timeline(g.current_user, bundle_id)
    return api_success(data=res)


@quote_negotiation_bp.route('/bundles/<int:bundle_id>/expire', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_quote_errors
def expire_bundle(bundle_id: int):
    res = QuoteNegotiationService.expire_bundle(g.current_user, bundle_id)
    return api_success(data=res, message=f"Quote bundle {res['bundle']['bundle_ref']} expired")


@quote_negotiation_bp.route('/analytics/margin-leakage', methods=['GET'])
@admin_required
@_handle_quote_errors
def get_margin_leakage_analytics():
    res = QuoteNegotiationService.get_margin_leakage_analytics(
        appliance_category=request.args.get('appliance_category')
    )
    return api_success(data=res)
