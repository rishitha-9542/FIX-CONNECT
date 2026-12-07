"""
FIXCONNECT - Diagnostic Knowledge REST Blueprint (/api/diagnostic-knowledge)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.diagnostic_knowledge.service import DiagnosticKnowledgeService
from backend.domains.diagnostic_knowledge.validators import DiagnosticKnowledgeError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

diagnostic_knowledge_bp = Blueprint(
    'diagnostic_knowledge',
    __name__,
    url_prefix='/api/diagnostic-knowledge',
)


def _handle_dkg_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except DiagnosticKnowledgeError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@diagnostic_knowledge_bp.route('/overview', methods=['GET'])
@login_required
@_handle_dkg_errors
def get_overview():
    return api_success(data=DiagnosticKnowledgeService.get_overview())


@diagnostic_knowledge_bp.route('/symptoms', methods=['POST'])
@admin_required
@_handle_dkg_errors
def create_symptom():
    payload = request.get_json(silent=True) or {}
    res = DiagnosticKnowledgeService.create_symptom(
        device_category=payload.get('device_category', ''),
        symptom_title=payload.get('symptom_title', ''),
        symptom_code=payload.get('symptom_code', ''),
        severity_hint=payload.get('severity_hint', 'MEDIUM'),
    )
    return api_success(data=res, message=f"Symptom {res['symptom_code']} added", status_code=201)


@diagnostic_knowledge_bp.route('/hypotheses', methods=['POST'])
@admin_required
@_handle_dkg_errors
def add_hypothesis():
    payload = request.get_json(silent=True) or {}
    res = DiagnosticKnowledgeService.add_hypothesis(payload)
    return api_success(data=res, message="Fault hypothesis linked", status_code=201)


@diagnostic_knowledge_bp.route('/recommend/<symptom_code>', methods=['GET'])
@login_required
@_handle_dkg_errors
def recommend_parts(symptom_code):
    return api_success(data=DiagnosticKnowledgeService.recommend_parts(symptom_code))


@diagnostic_knowledge_bp.route('/outcomes', methods=['POST'])
@login_required
@_handle_dkg_errors
def log_outcome():
    payload = request.get_json(silent=True) or {}
    res = DiagnosticKnowledgeService.log_outcome(
        booking_id=int(payload.get('booking_id', 0)),
        fault_node_id=int(payload.get('fault_node_id', 0)),
        actual_part_used=payload.get('actual_part_used', ''),
        first_time_fix=bool(payload.get('first_time_fix', True)),
    )
    return api_success(data=res, message="Field diagnostic outcome recorded", status_code=201)
