"""
FIXCONNECT - Customer Feedback, NPS Surveys & Review Moderation REST Blueprint (/api/customer-feedback)
"""

from functools import wraps
from flask import Blueprint, Response, g, request

from backend.domains.customer_feedback.service import CustomerFeedbackService
from backend.domains.customer_feedback.validators import CustomerFeedbackError
from backend.middleware.auth_middleware import (
    admin_required,
    customer_required,
    login_required,
    technician_required,
)
from backend.utils.response import api_error, api_success

customer_feedback_bp = Blueprint(
    'customer_feedback',
    __name__,
    url_prefix='/api/customer-feedback',
)


def _handle_cf_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except CustomerFeedbackError as exc:
            return api_error(exc.message, errors=exc.errors, status_code=exc.status_code)
    return wrapper


# ---------------------------------------------------------------------------
# Survey Templates CRUD
# ---------------------------------------------------------------------------

@customer_feedback_bp.route('/templates', methods=['GET'])
@login_required
@_handle_cf_errors
def list_templates():
    active_only = request.args.get('active_only', '').lower() in ('1', 'true', 'yes')
    templates = CustomerFeedbackService.list_templates(active_only=active_only)
    return api_success(data={'templates': templates, 'count': len(templates)})


@customer_feedback_bp.route('/templates/<int:template_id>', methods=['GET'])
@login_required
@_handle_cf_errors
def get_template(template_id: int):
    tpl = CustomerFeedbackService.get_template(template_id)
    return api_success(data={'template': tpl})


@customer_feedback_bp.route('/templates', methods=['POST'])
@admin_required
@_handle_cf_errors
def create_template():
    payload = request.get_json(silent=True) or {}
    tpl = CustomerFeedbackService.create_template(payload, actor_user_id=g.current_user.id)
    return api_success(
        data={'template': tpl},
        message=f"Survey template {tpl['template_code']} created",
        status_code=201,
    )


@customer_feedback_bp.route('/templates/<int:template_id>', methods=['PUT'])
@admin_required
@_handle_cf_errors
def update_template(template_id: int):
    payload = request.get_json(silent=True) or {}
    tpl = CustomerFeedbackService.update_template(template_id, payload)
    return api_success(
        data={'template': tpl},
        message=f"Survey template {tpl['template_code']} updated",
    )


@customer_feedback_bp.route('/templates/<int:template_id>', methods=['DELETE'])
@admin_required
@_handle_cf_errors
def delete_template(template_id: int):
    res = CustomerFeedbackService.delete_template(template_id)
    return api_success(data=res, message=f"Survey template {res['template_code']} deleted")


# ---------------------------------------------------------------------------
# Post-Repair Survey Submission & Retrieval
# ---------------------------------------------------------------------------

@customer_feedback_bp.route('/surveys', methods=['POST'])
@customer_required
@_handle_cf_errors
def submit_survey():
    payload = request.get_json(silent=True) or {}
    res = CustomerFeedbackService.submit_survey(g.current_user, payload)
    return api_success(
        data=res,
        message="Post-repair survey submitted successfully",
        status_code=201,
    )


@customer_feedback_bp.route('/surveys/my', methods=['GET'])
@login_required
@_handle_cf_errors
def list_my_surveys():
    rows = CustomerFeedbackService.list_my_surveys(g.current_user)
    return api_success(data={'surveys': rows, 'count': len(rows)})


@customer_feedback_bp.route('/surveys/<int:survey_id>', methods=['GET'])
@login_required
@_handle_cf_errors
def get_survey_detail(survey_id: int):
    res = CustomerFeedbackService.get_survey_detail(survey_id, g.current_user)
    return api_success(data=res)


@customer_feedback_bp.route('/surveys', methods=['GET'])
@admin_required
@_handle_cf_errors
def list_all_surveys():
    rows = CustomerFeedbackService.list_all_surveys(
        cohort_month=request.args.get('cohort_month'),
        nps_category=request.args.get('nps_category'),
        technician_id=request.args.get('technician_id', type=int),
        appliance_category=request.args.get('appliance_category'),
    )
    return api_success(data={'surveys': rows, 'count': len(rows)})


# ---------------------------------------------------------------------------
# Review Moderation Queue & Decisions
# ---------------------------------------------------------------------------

@customer_feedback_bp.route('/moderation/queue', methods=['GET'])
@admin_required
@_handle_cf_errors
def list_moderation_queue():
    auto_arg = request.args.get('auto_flagged')
    auto_flagged = None if auto_arg is None else (auto_arg.lower() in ('1', 'true', 'yes'))
    res = CustomerFeedbackService.list_moderation_queue(
        status=request.args.get('status'),
        reason_code=request.args.get('reason_code'),
        auto_flagged=auto_flagged,
    )
    return api_success(data=res)


@customer_feedback_bp.route('/moderation/<int:ticket_id>/decision', methods=['POST'])
@admin_required
@_handle_cf_errors
def decide_moderation(ticket_id: int):
    payload = request.get_json(silent=True) or {}
    res = CustomerFeedbackService.decide_moderation(ticket_id, payload, admin_user_id=g.current_user.id)
    return api_success(
        data=res,
        message=f"Review moderation updated to {res['ticket']['status']}",
    )


# ---------------------------------------------------------------------------
# Detractor Recovery Inbox & Resolution
# ---------------------------------------------------------------------------

@customer_feedback_bp.route('/detractors', methods=['GET'])
@admin_required
@_handle_cf_errors
def list_detractor_recoveries():
    res = CustomerFeedbackService.list_detractor_recoveries(
        status=request.args.get('status'),
        priority=request.args.get('priority'),
        technician_id=request.args.get('technician_id', type=int),
    )
    return api_success(data=res)


@customer_feedback_bp.route('/detractors/<int:recovery_id>', methods=['GET'])
@admin_required
@_handle_cf_errors
def get_detractor_recovery(recovery_id: int):
    rec = CustomerFeedbackService.get_detractor_recovery(recovery_id)
    return api_success(data={'recovery': rec})


@customer_feedback_bp.route('/detractors/<int:recovery_id>/resolve', methods=['POST', 'PUT'])
@admin_required
@_handle_cf_errors
def resolve_detractor_recovery(recovery_id: int):
    payload = request.get_json(silent=True) or {}
    rec = CustomerFeedbackService.update_detractor_recovery(
        recovery_id,
        payload,
        admin_user_id=g.current_user.id,
    )
    return api_success(
        data={'recovery': rec},
        message=f"Detractor recovery {rec['recovery_ref']} updated to {rec['status']}",
    )


# ---------------------------------------------------------------------------
# Technician CSAT Digest & NPS Analytics Overview / Export
# ---------------------------------------------------------------------------

@customer_feedback_bp.route('/technician/digest', methods=['GET'])
@admin_required
@_handle_cf_errors
def get_technician_digest():
    res = CustomerFeedbackService.get_technician_csat_digest(
        technician_id=request.args.get('technician_id', type=int),
        cohort_month=request.args.get('cohort_month'),
    )
    return api_success(data=res)


@customer_feedback_bp.route('/technician/my-digest', methods=['GET'])
@technician_required
@_handle_cf_errors
def get_my_technician_digest():
    res = CustomerFeedbackService.get_my_technician_digest(
        g.current_user,
        cohort_month=request.args.get('cohort_month'),
    )
    return api_success(data=res)


@customer_feedback_bp.route('/analytics/overview', methods=['GET'])
@admin_required
@_handle_cf_errors
def get_analytics_overview():
    res = CustomerFeedbackService.get_analytics_overview(
        cohort_month=request.args.get('cohort_month'),
        appliance_category=request.args.get('appliance_category'),
    )
    return api_success(data=res)


@customer_feedback_bp.route('/analytics/export', methods=['GET'])
@admin_required
@_handle_cf_errors
def export_analytics():
    res = CustomerFeedbackService.export_analytics(
        dataset=request.args.get('dataset', 'responses'),
        fmt=request.args.get('format', 'csv'),
        cohort_month=request.args.get('cohort_month'),
    )
    if res['format'] == 'json':
        return api_success(data=res)
    return Response(
        res['content'],
        status=200,
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename="{res["filename"]}"'},
    )
