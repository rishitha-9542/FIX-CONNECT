"""
FIXCONNECT - Quality Operations REST Blueprint (/api/qa)
"""

from functools import wraps
from flask import Blueprint, Response, g, request

from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success
from backend.domains.quality_ops.service import QualityOpsService
from backend.domains.quality_ops.validators import QualityOpsError

quality_ops_bp = Blueprint('quality_ops', __name__, url_prefix='/api/qa')


def _handle_qa_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except QualityOpsError as exc:
            return api_error(exc.message, errors=exc.errors, status_code=exc.status_code)
    return wrapper


@quality_ops_bp.route('/templates', methods=['GET'])
@login_required
@_handle_qa_errors
def list_templates():
    tpls = QualityOpsService.list_templates()
    return api_success(data={'templates': tpls, 'count': len(tpls)})


@quality_ops_bp.route('/templates', methods=['POST'])
@admin_required
@_handle_qa_errors
def create_template():
    tpl = QualityOpsService.create_template(request.get_json(silent=True) or {}, actor_user_id=g.current_user.id)
    return api_success(data=tpl, message="QA template created", status_code=201)


@quality_ops_bp.route('/sampling/check', methods=['POST'])
@admin_required
@_handle_qa_errors
def check_sampling():
    payload = request.get_json(silent=True) or {}
    res = QualityOpsService.check_sampling(
        booking_id=payload.get('booking_id'),
        technician_id=payload.get('technician_id'),
        job_amount=float(payload.get('job_amount', 0) or 0),
    )
    return api_success(data=res)


@quality_ops_bp.route('/runs', methods=['POST'])
@admin_required
@_handle_qa_errors
def submit_run():
    res = QualityOpsService.submit_inspection_run(request.get_json(silent=True) or {}, auditor_user_id=g.current_user.id)
    return api_success(data=res, message="QA inspection recorded", status_code=201)


@quality_ops_bp.route('/runs', methods=['GET'])
@admin_required
@_handle_qa_errors
def list_runs():
    passed_arg = request.args.get('passed')
    passed_bool = None if passed_arg is None else (passed_arg.lower() == 'true')
    runs = QualityOpsService.list_runs(passed=passed_bool, technician_id=request.args.get('technician_id', type=int))
    return api_success(data={'runs': runs, 'count': len(runs)})


@quality_ops_bp.route('/capa', methods=['GET'])
@admin_required
@_handle_qa_errors
def list_capas():
    capas = QualityOpsService.list_capas(
        status=request.args.get('status'),
        technician_id=request.args.get('technician_id', type=int),
    )
    return api_success(data={'capas': capas, 'count': len(capas)})


@quality_ops_bp.route('/capa/<int:capa_id>/transition', methods=['POST'])
@admin_required
@_handle_qa_errors
def transition_capa(capa_id: int):
    capa = QualityOpsService.update_capa(capa_id, request.get_json(silent=True) or {}, actor_user_id=g.current_user.id)
    return api_success(data=capa, message=f"CAPA transitioned to {capa['status']}")


@quality_ops_bp.route('/holds', methods=['GET'])
@admin_required
@_handle_qa_errors
def list_holds():
    holds = QualityOpsService.list_holds()
    return api_success(data={'holds': holds, 'count': len(holds)})


@quality_ops_bp.route('/holds/<int:hold_id>/reinstate', methods=['POST'])
@admin_required
@_handle_qa_errors
def reinstate_hold(hold_id: int):
    payload = request.get_json(silent=True) or {}
    hold = QualityOpsService.reinstate_hold(hold_id, payload.get('reinstatement_notes'), actor_user_id=g.current_user.id)
    return api_success(data=hold, message="Technician quality hold reinstated")


@quality_ops_bp.route('/analytics/overview', methods=['GET'])
@admin_required
@_handle_qa_errors
def overview():
    return api_success(data=QualityOpsService.overview_metrics())


@quality_ops_bp.route('/analytics/audits.csv', methods=['GET'])
@admin_required
@_handle_qa_errors
def export_csv():
    return Response(
        QualityOpsService.export_runs_csv(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename="qa_inspection_runs.csv"'},
    )
