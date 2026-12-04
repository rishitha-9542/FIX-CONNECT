"""
FIXCONNECT - Scheduled Exports & Executive Briefing REST Blueprint (/api/scheduled-exports)
"""

from functools import wraps
from flask import Blueprint, Response, g, request

from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success
from backend.domains.scheduled_exports.service import ScheduledExportsService
from backend.domains.scheduled_exports.validators import ScheduledExportError

scheduled_exports_bp = Blueprint(
    'scheduled_exports',
    __name__,
    url_prefix='/api/scheduled-exports',
)


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ScheduledExportError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@scheduled_exports_bp.route('/datasets', methods=['GET'])
@admin_required
@_handle_errors
def get_datasets_catalog():
    return api_success(data=ScheduledExportsService.get_catalog_metadata())


@scheduled_exports_bp.route('/overview', methods=['GET'])
@admin_required
@_handle_errors
def get_overview():
    return api_success(data=ScheduledExportsService.get_overview_metrics())


# ---------------------------------------------------------------------------
# Saved Report Filters
# ---------------------------------------------------------------------------

@scheduled_exports_bp.route('/filters', methods=['POST'])
@admin_required
@_handle_errors
def create_filter():
    created = ScheduledExportsService.create_filter(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=created, message="Saved report filter created", status_code=201)


@scheduled_exports_bp.route('/filters', methods=['GET'])
@admin_required
@_handle_errors
def list_filters():
    active_raw = request.args.get('active')
    active_only = str(active_raw or '').strip().lower() in ('true', '1')
    rows = ScheduledExportsService.list_filters(
        dataset_key=request.args.get('dataset_key'),
        active_only=active_only,
    )
    return api_success(data={'filters': rows, 'count': len(rows)})


@scheduled_exports_bp.route('/filters/<int:filter_id>', methods=['GET'])
@admin_required
@_handle_errors
def get_filter(filter_id: int):
    return api_success(data=ScheduledExportsService.get_filter(filter_id))


@scheduled_exports_bp.route('/filters/<int:filter_id>', methods=['PUT'])
@admin_required
@_handle_errors
def update_filter(filter_id: int):
    updated = ScheduledExportsService.update_filter(
        filter_id,
        request.get_json(silent=True) or {},
    )
    return api_success(data=updated, message="Saved report filter updated")


# ---------------------------------------------------------------------------
# Scheduled Briefing Jobs
# ---------------------------------------------------------------------------

@scheduled_exports_bp.route('/schedules', methods=['POST'])
@admin_required
@_handle_errors
def create_schedule():
    created = ScheduledExportsService.create_schedule(request.get_json(silent=True) or {})
    return api_success(data=created, message="Scheduled briefing job created", status_code=201)


@scheduled_exports_bp.route('/schedules', methods=['GET'])
@admin_required
@_handle_errors
def list_schedules():
    active_raw = request.args.get('active')
    active_only = str(active_raw or '').strip().lower() in ('true', '1')
    rows = ScheduledExportsService.list_schedules(
        cadence=request.args.get('cadence'),
        active_only=active_only,
    )
    return api_success(data={'schedules': rows, 'count': len(rows)})


@scheduled_exports_bp.route('/schedules/<int:schedule_id>', methods=['PUT'])
@admin_required
@_handle_errors
def update_schedule(schedule_id: int):
    updated = ScheduledExportsService.update_schedule(
        schedule_id,
        request.get_json(silent=True) or {},
    )
    return api_success(data=updated, message="Scheduled briefing job updated")


@scheduled_exports_bp.route('/schedules/run-due', methods=['POST'])
@admin_required
@_handle_errors
def run_due_schedules():
    result = ScheduledExportsService.run_due_schedules(actor_user_id=g.current_user.id)
    return api_success(
        data=result,
        message=f"Executed {result['executed_count']} due briefing schedule(s)",
    )


# ---------------------------------------------------------------------------
# Export Job Execution, Signed Download & History
# ---------------------------------------------------------------------------

@scheduled_exports_bp.route('/jobs/run', methods=['POST'])
@admin_required
@_handle_errors
def run_export_job():
    artifact = ScheduledExportsService.run_export_job(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(
        data=artifact,
        message=f"Export job {artifact['job_ref']} ready ({artifact['row_count']} rows)",
        status_code=201,
    )


@scheduled_exports_bp.route('/jobs', methods=['GET'])
@scheduled_exports_bp.route('/jobs/history', methods=['GET'])
@admin_required
@_handle_errors
def list_job_history():
    schedule_raw = request.args.get('schedule_id')
    schedule_id = int(schedule_raw) if schedule_raw and schedule_raw.isdigit() else None
    limit_raw = request.args.get('limit', '50')
    limit = int(limit_raw) if str(limit_raw).isdigit() else 50

    rows = ScheduledExportsService.list_job_history(
        dataset_key=request.args.get('dataset_key'),
        status=request.args.get('status'),
        schedule_id=schedule_id,
        limit=limit,
    )
    return api_success(data={'jobs': rows, 'count': len(rows)})


@scheduled_exports_bp.route('/jobs/<int:artifact_id>', methods=['GET'])
@admin_required
@_handle_errors
def get_job_detail(artifact_id: int):
    include_content = str(request.args.get('include_content', '')).strip().lower() in ('true', '1')
    detail = ScheduledExportsService.get_job_detail(artifact_id, include_content=include_content)
    return api_success(data=detail)


@scheduled_exports_bp.route('/jobs/<int:artifact_id>/download', methods=['GET'])
@admin_required
@_handle_errors
def download_job_artifact(artifact_id: int):
    token = request.args.get('token')
    dl = ScheduledExportsService.download_artifact(artifact_id, token=token)
    return Response(
        dl['content_body'],
        mimetype=dl['mimetype'],
        headers={
            'Content-Disposition': f'attachment; filename="{dl["filename"]}"',
            'X-Content-SHA256': dl['content_sha256'],
        },
    )
