"""
FIXCONNECT - Communications Templates REST Blueprint (/api/comms-templates)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success
from backend.domains.comms_templates.service import CommsTemplateService
from backend.domains.comms_templates.template_engine import CommsTemplateError

comms_templates_bp = Blueprint(
    'comms_templates',
    __name__,
    url_prefix='/api/comms-templates',
)


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except CommsTemplateError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@comms_templates_bp.route('', methods=['POST'])
@admin_required
@_handle_errors
def create_template():
    tpl = CommsTemplateService.create_template(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=tpl, message="Communications template created", status_code=201)


@comms_templates_bp.route('', methods=['GET'])
@admin_required
@_handle_errors
def list_templates():
    rows = CommsTemplateService.list_templates(
        channel=request.args.get('channel'),
        event_trigger=request.args.get('event_trigger'),
        status=request.args.get('status'),
    )
    return api_success(data={'templates': rows, 'count': len(rows)})


@comms_templates_bp.route('/<int:template_id>', methods=['GET'])
@admin_required
@_handle_errors
def get_template(template_id: int):
    tpl = CommsTemplateService.get_template(template_id)
    return api_success(data=tpl)


@comms_templates_bp.route('/<int:template_id>', methods=['PUT'])
@admin_required
@_handle_errors
def update_template(template_id: int):
    tpl = CommsTemplateService.update_template(
        template_id,
        request.get_json(silent=True) or {},
    )
    return api_success(data=tpl, message="Communications template updated")


@comms_templates_bp.route('/<int:template_id>/archive', methods=['POST'])
@admin_required
@_handle_errors
def archive_template(template_id: int):
    tpl = CommsTemplateService.archive_template(template_id)
    return api_success(data=tpl, message="Communications template archived")


@comms_templates_bp.route('/<int:template_id>/approve', methods=['POST'])
@admin_required
@_handle_errors
def approve_template(template_id: int):
    tpl = CommsTemplateService.approve_template(template_id)
    return api_success(data=tpl, message="Communications template approved for dispatch")


@comms_templates_bp.route('/<int:template_id>/variants', methods=['POST'])
@admin_required
@_handle_errors
def publish_variant(template_id: int):
    result = CommsTemplateService.publish_variant(
        template_id,
        request.get_json(silent=True) or {},
    )
    return api_success(
        data=result,
        message=f"Published {result['variant']['variant_label']} (v{result['variant']['version_num']})",
        status_code=201,
    )


@comms_templates_bp.route('/<int:template_id>/render-preview', methods=['POST'])
@admin_required
@_handle_errors
def render_preview(template_id: int):
    result = CommsTemplateService.dry_run_render(
        template_id,
        request.get_json(silent=True) or {},
    )
    return api_success(data=result, message="Dry-run render preview generated")


@comms_templates_bp.route('/<int:template_id>/simulate-dispatch', methods=['POST'])
@admin_required
@_handle_errors
def simulate_dispatch(template_id: int):
    result = CommsTemplateService.simulate_dispatch(
        template_id,
        request.get_json(silent=True) or {},
    )
    return api_success(
        data=result,
        message=f"Simulated dispatch ({result['audit_log']['delivery_status']})",
        status_code=201,
    )


@comms_templates_bp.route('/<int:template_id>/analytics', methods=['GET'])
@admin_required
@_handle_errors
def template_analytics(template_id: int):
    stats = CommsTemplateService.get_template_analytics(template_id)
    return api_success(data=stats)


@comms_templates_bp.route('/analytics/overview', methods=['GET'])
@admin_required
@_handle_errors
def analytics_overview():
    stats = CommsTemplateService.get_global_analytics()
    return api_success(data=stats)


@comms_templates_bp.route('/audit-logs', methods=['GET'])
@admin_required
@_handle_errors
def list_audit_logs():
    tpl_id_raw = request.args.get('template_id')
    tpl_id = int(tpl_id_raw) if tpl_id_raw and tpl_id_raw.isdigit() else None
    limit_raw = request.args.get('limit', '50')
    limit = int(limit_raw) if limit_raw.isdigit() else 50
    logs = CommsTemplateService.list_audit_logs(
        template_id=tpl_id,
        channel=request.args.get('channel'),
        delivery_status=request.args.get('delivery_status'),
        limit=limit,
    )
    return api_success(data={'audit_logs': logs, 'count': len(logs)})
