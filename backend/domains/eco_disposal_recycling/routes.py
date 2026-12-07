"""
FIXCONNECT - Eco Disposal & Recycling REST Blueprint (/api/eco-recycling)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.eco_disposal_recycling.service import EcoDisposalService
from backend.domains.eco_disposal_recycling.validators import EcoDisposalError
from backend.middleware.auth_middleware import login_required, roles_required
from backend.utils.response import api_error, api_success

eco_disposal_recycling_bp = Blueprint(
    'eco_disposal_recycling',
    __name__,
    url_prefix='/api/eco-recycling',
)


def _handle_eco_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except EcoDisposalError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@eco_disposal_recycling_bp.route('/overview', methods=['GET'])
@login_required
@_handle_eco_errors
def get_overview():
    return api_success(data=EcoDisposalService.get_overview())


@eco_disposal_recycling_bp.route('/pickups', methods=['POST'])
@login_required
@_handle_eco_errors
def schedule_pickup():
    payload = request.get_json(silent=True) or {}
    res = EcoDisposalService.schedule_pickup(
        customer_id=int(payload.get('customer_id') or g.current_user.id),
        appliance_category=payload.get('appliance_category', ''),
        estimated_weight_kg=float(payload.get('estimated_weight_kg', 0.0)),
    )
    return api_success(data=res, message=f"Pickup {res['pickup_ref']} scheduled", status_code=201)


@eco_disposal_recycling_bp.route('/pickups/<int:pickup_id>/manifest', methods=['POST'])
@roles_required('ADMIN', 'TECHNICIAN')
@_handle_eco_errors
def dispatch_manifest(pickup_id):
    payload = request.get_json(silent=True) or {}
    res = EcoDisposalService.dispatch_manifest(
        pickup_id=pickup_id,
        recycler_code=payload.get('recycler_code', ''),
        actual_weight_kg=float(payload.get('actual_weight_kg', 0.0)),
        cpcb_form_code=payload.get('cpcb_form_code', 'FORM-6-EW'),
    )
    return api_success(data=res, message='Manifest & green credits issued', status_code=201)
