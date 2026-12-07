"""
FIXCONNECT - Skill Certification & Dispatch Eligibility REST Blueprint (/api/skill-certification)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.skill_certification.service import SkillCertificationService
from backend.domains.skill_certification.validators import SkillCertError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

skill_certification_bp = Blueprint(
    'skill_certification',
    __name__,
    url_prefix='/api/skill-certification',
)


def _handle_sc_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SkillCertError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@skill_certification_bp.route('/overview', methods=['GET'])
@login_required
@_handle_sc_errors
def get_overview():
    return api_success(data=SkillCertificationService.get_overview())


@skill_certification_bp.route('/tracks', methods=['POST'])
@admin_required
@_handle_sc_errors
def create_track():
    payload = request.get_json(silent=True) or {}
    res = SkillCertificationService.create_track(payload)
    return api_success(data=res, message=f"Track {res['track_code']} created", status_code=201)


@skill_certification_bp.route('/assessments', methods=['POST'])
@login_required
@_handle_sc_errors
def record_assessment():
    payload = request.get_json(silent=True) or {}
    res = SkillCertificationService.record_mentor_assessment(payload)
    return api_success(data=res, message="Mentor ride-along assessment logged", status_code=201)


@skill_certification_bp.route('/licenses', methods=['POST'])
@admin_required
@_handle_sc_errors
def issue_license():
    payload = request.get_json(silent=True) or {}
    res = SkillCertificationService.issue_license(
        int(payload.get('technician_id', 0)),
        int(payload.get('track_id', 0)),
        int(payload.get('practical_score', 0)),
    )
    return api_success(data=res, message=f"License {res['license_number']} issued", status_code=201)


@skill_certification_bp.route('/licenses/<int:license_id>/revoke', methods=['POST'])
@admin_required
@_handle_sc_errors
def revoke_license(license_id):
    res = SkillCertificationService.revoke_license(license_id)
    return api_success(data=res, message="License revoked")


@skill_certification_bp.route('/eligibility/check', methods=['POST'])
@login_required
@_handle_sc_errors
def check_eligibility():
    payload = request.get_json(silent=True) or {}
    res = SkillCertificationService.evaluate_dispatch_eligibility(
        int(payload.get('technician_id', 0)),
        payload.get('device_category', ''),
    )
    return api_success(data=res)
