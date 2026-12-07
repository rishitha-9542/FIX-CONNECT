"""
FIXCONNECT - Support Call QA REST Blueprint (/api/support-qa)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.support_call_qa.service import SupportCallQaService
from backend.domains.support_call_qa.validators import SupportQaError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

support_call_qa_bp = Blueprint(
    'support_call_qa',
    __name__,
    url_prefix='/api/support-qa',
)


def _handle_cqa_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SupportQaError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@support_call_qa_bp.route('/overview', methods=['GET'])
@login_required
@_handle_cqa_errors
def get_overview():
    return api_success(data=SupportCallQaService.get_overview())


@support_call_qa_bp.route('/rubrics', methods=['POST'])
@admin_required
@_handle_cqa_errors
def create_rubric():
    payload = request.get_json(silent=True) or {}
    res = SupportCallQaService.create_rubric(
        title=payload.get('title', ''),
        rubric_code=payload.get('rubric_code', ''),
        passing_score=float(payload.get('passing_score', 80.0)),
    )
    return api_success(data=res, message=f"Rubric {res['rubric_code']} saved", status_code=201)


@support_call_qa_bp.route('/audits', methods=['POST'])
@admin_required
@_handle_cqa_errors
def submit_audit():
    payload = request.get_json(silent=True) or {}
    res = SupportCallQaService.submit_audit(
        rubric_id=int(payload.get('rubric_id', 0)),
        agent_id=int(payload.get('agent_id', 1)),
        ticket_ref=payload.get('ticket_ref', ''),
        empathy_score=float(payload.get('empathy_score', 0.0)),
        policy_score=float(payload.get('policy_score', 0.0)),
        resolution_score=float(payload.get('resolution_score', 0.0)),
    )
    return api_success(data=res, message="QA audit graded", status_code=201)


@support_call_qa_bp.route('/calibration', methods=['POST'])
@admin_required
@_handle_cqa_errors
def record_calibration():
    payload = request.get_json(silent=True) or {}
    res = SupportCallQaService.record_calibration(
        reviewer_a_score=float(payload.get('reviewer_a_score', 0.0)),
        reviewer_b_score=float(payload.get('reviewer_b_score', 0.0)),
    )
    return api_success(data=res, message="QA calibration logged", status_code=201)
