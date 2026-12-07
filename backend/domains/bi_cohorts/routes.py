"""
FIXCONNECT - Business Intelligence Cohort Retention & Margin Waterfalls REST Blueprint (/api/bi-cohorts)
"""

from functools import wraps
from flask import Blueprint, Response, request

from backend.domains.bi_cohorts.service import BiCohortsService
from backend.domains.bi_cohorts.validators import BiCohortsError, BiValidationError
from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success

bi_cohorts_bp = Blueprint(
    'bi_cohorts',
    __name__,
    url_prefix='/api/bi-cohorts',
)


def _handle_bi_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except BiCohortsError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@bi_cohorts_bp.route('/overview', methods=['GET'])
@admin_required
@_handle_bi_errors
def get_overview():
    res = BiCohortsService.get_executive_overview(
        period_month=request.args.get('period_month'),
    )
    return api_success(data=res)


@bi_cohorts_bp.route('/cohorts/snapshots', methods=['POST'])
@admin_required
@_handle_bi_errors
def create_cohort_snapshot():
    payload = request.get_json(silent=True) or {}
    if request.args.get('upsert') in ('1', 'true', 'yes'):
        payload['upsert'] = True
    res = BiCohortsService.record_cohort_snapshot(payload)
    status_code = 201 if res['action'] == 'created' else 200
    return api_success(
        data=res,
        message=f"Cohort snapshot {res['snapshot']['snapshot_ref']} {res['action']}",
        status_code=status_code,
    )


@bi_cohorts_bp.route('/cohorts/snapshots', methods=['GET'])
@admin_required
@_handle_bi_errors
def list_cohort_snapshots():
    rows = BiCohortsService.list_cohort_snapshots(
        cohort_month=request.args.get('cohort_month'),
        acquisition_channel=request.args.get('acquisition_channel'),
        health_grade=request.args.get('health_grade'),
    )
    return api_success(data={'snapshots': rows, 'count': len(rows)})


@bi_cohorts_bp.route('/cohorts/snapshots/<int:snapshot_id>', methods=['GET'])
@admin_required
@_handle_bi_errors
def get_cohort_snapshot(snapshot_id: int):
    row = BiCohortsService.get_cohort_snapshot(snapshot_id)
    return api_success(data={'snapshot': row})


@bi_cohorts_bp.route('/cohorts/snapshots/<int:snapshot_id>', methods=['DELETE'])
@admin_required
@_handle_bi_errors
def delete_cohort_snapshot(snapshot_id: int):
    res = BiCohortsService.delete_cohort_snapshot(snapshot_id)
    return api_success(data=res, message=f"Cohort snapshot {res['snapshot_ref']} deleted")


@bi_cohorts_bp.route('/cohorts/retention-curve', methods=['GET'])
@admin_required
@_handle_bi_errors
def get_retention_curve():
    cohort_month = request.args.get('cohort_month')
    if not cohort_month:
        raise BiValidationError("cohort_month query parameter is required (YYYY-MM).")
    res = BiCohortsService.get_retention_curve(
        cohort_month=cohort_month,
        acquisition_channel=request.args.get('acquisition_channel'),
    )
    return api_success(data=res)


@bi_cohorts_bp.route('/cohorts/channels', methods=['GET'])
@admin_required
@_handle_bi_errors
def get_channel_summary():
    res = BiCohortsService.get_channel_ltv_cac_summary(
        cohort_month=request.args.get('cohort_month'),
    )
    return api_success(data=res)


@bi_cohorts_bp.route('/waterfalls', methods=['POST'])
@admin_required
@_handle_bi_errors
def create_waterfall():
    payload = request.get_json(silent=True) or {}
    if request.args.get('upsert') in ('1', 'true', 'yes'):
        payload['upsert'] = True
    res = BiCohortsService.record_margin_waterfall(payload)
    status_code = 201 if res['action'] == 'created' else 200
    return api_success(
        data=res,
        message=f"Category waterfall {res['waterfall']['waterfall_ref']} {res['action']}",
        status_code=status_code,
    )


@bi_cohorts_bp.route('/waterfalls', methods=['GET'])
@admin_required
@_handle_bi_errors
def list_waterfalls():
    res = BiCohortsService.list_margin_waterfalls(
        period_month=request.args.get('period_month'),
        appliance_category=request.args.get('appliance_category'),
    )
    return api_success(data=res)


@bi_cohorts_bp.route('/waterfalls/<int:waterfall_id>', methods=['GET'])
@admin_required
@_handle_bi_errors
def get_waterfall(waterfall_id: int):
    res = BiCohortsService.get_margin_waterfall(waterfall_id)
    return api_success(data=res)


@bi_cohorts_bp.route('/tech-economics', methods=['POST'])
@admin_required
@_handle_bi_errors
def record_tech_economics():
    payload = request.get_json(silent=True) or {}
    if request.args.get('upsert') in ('1', 'true', 'yes'):
        payload['upsert'] = True
    res = BiCohortsService.record_tech_unit_economics(payload)
    status_code = 201 if res['action'] == 'created' else 200
    return api_success(
        data=res,
        message=f"Technician unit economics {res['unit_economics']['econ_ref']} {res['action']}",
        status_code=status_code,
    )


@bi_cohorts_bp.route('/tech-economics', methods=['GET'])
@admin_required
@_handle_bi_errors
def list_tech_economics():
    res = BiCohortsService.list_tech_unit_economics(
        period_month=request.args.get('period_month'),
        technician_id=request.args.get('technician_id', type=int),
    )
    return api_success(data=res)


@bi_cohorts_bp.route('/tech-economics/<int:econ_id>', methods=['GET'])
@admin_required
@_handle_bi_errors
def get_tech_economics(econ_id: int):
    res = BiCohortsService.get_tech_unit_economics(econ_id)
    return api_success(data=res)


@bi_cohorts_bp.route('/export', methods=['GET'])
@admin_required
@_handle_bi_errors
def export_csv():
    csv_text, filename = BiCohortsService.export_dataset_csv(
        dataset=request.args.get('dataset', 'cohorts'),
        month=request.args.get('month'),
        acquisition_channel=request.args.get('acquisition_channel'),
    )
    return Response(
        csv_text,
        status=200,
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'},
    )
