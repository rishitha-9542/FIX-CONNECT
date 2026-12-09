"""
FIXCONNECT - Live Video Triage REST Blueprint (/api/video-triage)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.live_video_triage.service import LiveVideoTriageService
from backend.domains.live_video_triage.validators import VideoTriageError
from backend.middleware.auth_middleware import login_required, roles_required
from backend.utils.response import api_error, api_success

live_video_triage_bp = Blueprint(
    'live_video_triage',
    __name__,
    url_prefix='/api/video-triage',
)


def _handle_lvt_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except VideoTriageError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@live_video_triage_bp.route('/overview', methods=['GET'])
@login_required
@_handle_lvt_errors
def get_overview():
    return api_success(data=LiveVideoTriageService.get_overview())


@live_video_triage_bp.route('/sessions', methods=['POST'])
@login_required
@_handle_lvt_errors
def create_session():
    payload = request.get_json(silent=True) or {}
    res = LiveVideoTriageService.create_session(
        customer_id=int(payload.get('customer_id') or g.current_user.id),
        appliance_type=payload.get('appliance_type', ''),
        symptom_summary=payload.get('symptom_summary', ''),
        media_stream_token=payload.get('media_stream_token', ''),
    )
    return api_success(data=res, message=f"Video triage {res['session_ref']} queued", status_code=201)


@live_video_triage_bp.route('/sessions/<int:session_id>/assess', methods=['POST'])
@roles_required('ADMIN', 'TECHNICIAN')
@_handle_lvt_errors
def submit_assessment(session_id):
    payload = request.get_json(silent=True) or {}
    res = LiveVideoTriageService.submit_assessment(
        session_id=session_id,
        technician_id=int(payload.get('technician_id') or g.current_user.id),
        probable_fault_code=payload.get('probable_fault_code', ''),
        verdict=payload.get('verdict', ''),
        notes=payload.get('notes', ''),
        prestage_sku=payload.get('prestage_sku', ''),
        prestage_qty=int(payload.get('prestage_qty', 1)),
        prestage_unit_inr=float(payload.get('prestage_unit_inr', 0.0)),
        hub_code=payload.get('hub_code', 'BLR-CENTRAL'),
    )
    return api_success(data=res, message='Triage assessment recorded', status_code=201)


@live_video_triage_bp.route('/sessions/<int:session_id>/outcome', methods=['POST'])
@login_required
@_handle_lvt_errors
def record_outcome(session_id):
    payload = request.get_json(silent=True) or {}
    res = LiveVideoTriageService.record_outcome(
        session_id=session_id,
        first_visit_fixed=bool(payload.get('first_visit_fixed', True)),
        visit_avoided=bool(payload.get('visit_avoided', False)),
        customer_rating=int(payload.get('customer_rating', 5)),
    )
    return api_success(data=res, message='Triage outcome saved', status_code=201)
