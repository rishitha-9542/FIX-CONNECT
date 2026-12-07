"""
FIXCONNECT - Technician Mentorship REST Blueprint (/api/mentorship)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.technician_mentorship.service import TechnicianMentorshipService
from backend.domains.technician_mentorship.validators import MentorshipError
from backend.middleware.auth_middleware import admin_required, login_required, roles_required
from backend.utils.response import api_error, api_success

technician_mentorship_bp = Blueprint(
    'technician_mentorship',
    __name__,
    url_prefix='/api/mentorship',
)


def _handle_tm_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except MentorshipError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@technician_mentorship_bp.route('/overview', methods=['GET'])
@login_required
@_handle_tm_errors
def get_overview():
    return api_success(data=TechnicianMentorshipService.get_overview())


@technician_mentorship_bp.route('/pairings', methods=['POST'])
@admin_required
@_handle_tm_errors
def create_pairing():
    payload = request.get_json(silent=True) or {}
    res = TechnicianMentorshipService.create_pairing(
        mentor_tech_id=int(payload.get('mentor_tech_id', 0)),
        apprentice_tech_id=int(payload.get('apprentice_tech_id', 0)),
        appliance_track=payload.get('appliance_track', 'AC'),
        target_sessions=int(payload.get('target_sessions', 3)),
    )
    return api_success(data=res, message=f"Pairing {res['pairing_ref']} created", status_code=201)


@technician_mentorship_bp.route('/sessions', methods=['POST'])
@roles_required('ADMIN', 'TECHNICIAN')
@_handle_tm_errors
def log_shadow_session():
    payload = request.get_json(silent=True) or {}
    res = TechnicianMentorshipService.log_shadow_session(
        pairing_id=int(payload.get('pairing_id', 0)),
        booking_ref=payload.get('booking_ref', ''),
        mentor_score=int(payload.get('mentor_score', 0)),
        safety_passed=bool(payload.get('safety_passed', True)),
        notes=payload.get('notes', ''),
    )
    return api_success(data=res, message='Shadow session logged', status_code=201)
