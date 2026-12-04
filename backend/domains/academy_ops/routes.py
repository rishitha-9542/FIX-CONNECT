"""
FIXCONNECT - Academy LMS & Toolkit Calibration REST Blueprint (/api/academy)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required, login_required, roles_required
from backend.utils.response import api_error, api_success
from backend.domains.academy_ops.service import AcademyOpsService
from backend.domains.academy_ops.validators import AcademyOpsError

academy_ops_bp = Blueprint('academy_ops', __name__, url_prefix='/api/academy')


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except AcademyOpsError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@academy_ops_bp.route('/courses/sync', methods=['POST'])
@admin_required
@_handle_errors
def sync_courses():
    rows = AcademyOpsService.sync_curriculum_courses()
    return api_success(data={'courses': rows, 'count': len(rows)}, message="Canonical curriculum synchronized")


@academy_ops_bp.route('/courses', methods=['POST'])
@admin_required
@_handle_errors
def create_course():
    course = AcademyOpsService.create_course(request.get_json(silent=True) or {})
    return api_success(data=course, message=f"Course {course['course_code']} created", status_code=201)


@academy_ops_bp.route('/courses', methods=['GET'])
@login_required
@_handle_errors
def list_courses():
    rows = AcademyOpsService.list_courses(active_only=request.args.get('all') != '1')
    return api_success(data={'courses': rows, 'count': len(rows)})


@academy_ops_bp.route('/enrollments', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def create_enrollment():
    payload = request.get_json(silent=True) or {}
    actor = g.current_user
    actor_role = (actor.role or '').lower()
    tech_id = int(payload['technician_id']) if (actor_role == 'admin' and payload.get('technician_id')) else actor.id
    course_id = int(payload.get('course_id') or 0)
    enrollment = AcademyOpsService.enroll_technician(course_id, technician_id=tech_id)
    return api_success(data=enrollment, message="Technician enrolled", status_code=201)


@academy_ops_bp.route('/enrollments', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def list_enrollments():
    actor = g.current_user
    actor_role = (actor.role or '').lower()
    tech_id = request.args.get('technician_id', type=int) if actor_role == 'admin' else actor.id
    rows = AcademyOpsService.list_enrollments(technician_id=tech_id, status=request.args.get('status'))
    return api_success(data={'enrollments': rows, 'count': len(rows)})


@academy_ops_bp.route('/enrollments/<int:enrollment_id>/exam', methods=['POST'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def submit_exam(enrollment_id: int):
    enrollment = AcademyOpsService.submit_theory_exam(
        enrollment_id,
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
        actor_role=(g.current_user.role or '').lower(),
    )
    return api_success(data=enrollment, message=f"Exam graded ({enrollment['status']})")


@academy_ops_bp.route('/enrollments/<int:enrollment_id>/signoff', methods=['POST'])
@admin_required
@_handle_errors
def record_signoff(enrollment_id: int):
    result = AcademyOpsService.record_practical_signoff(
        enrollment_id,
        request.get_json(silent=True) or {},
        supervisor_user_id=g.current_user.id,
    )
    return api_success(data=result, message="Practical lab signoff recorded", status_code=201)


@academy_ops_bp.route('/toolkits', methods=['POST'])
@admin_required
@_handle_errors
def register_toolkit():
    asset = AcademyOpsService.register_toolkit(request.get_json(silent=True) or {})
    return api_success(data=asset, message=f"Toolkit {asset['asset_tag']} registered", status_code=201)


@academy_ops_bp.route('/toolkits', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def list_toolkits():
    actor = g.current_user
    actor_role = (actor.role or '').lower()
    tech_id = request.args.get('technician_id', type=int) if actor_role == 'admin' else actor.id
    rows = AcademyOpsService.list_toolkits(technician_id=tech_id, status=request.args.get('status'))
    return api_success(data={'toolkits': rows, 'count': len(rows)})


@academy_ops_bp.route('/toolkits/<int:toolkit_id>/assign', methods=['POST'])
@admin_required
@_handle_errors
def assign_toolkit(toolkit_id: int):
    payload = request.get_json(silent=True) or {}
    tech_id = int(payload.get('technician_id') or 0)
    asset = AcademyOpsService.assign_toolkit(toolkit_id, technician_id=tech_id)
    return api_success(data=asset, message=f"Toolkit assigned to technician #{tech_id}")


@academy_ops_bp.route('/toolkits/<int:toolkit_id>/calibrate', methods=['POST'])
@admin_required
@_handle_errors
def calibrate_toolkit(toolkit_id: int):
    res = AcademyOpsService.record_calibration(
        toolkit_id,
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=res, message="Calibration certificate recorded", status_code=201)


@academy_ops_bp.route('/toolkits/lockout-sweep', methods=['POST'])
@admin_required
@_handle_errors
def lockout_sweep():
    res = AcademyOpsService.run_calibration_lockout_sweep()
    return api_success(data=res, message="Calibration lockout sweep completed")


@academy_ops_bp.route('/readiness/<int:technician_id>', methods=['GET'])
@roles_required('TECHNICIAN', 'ADMIN')
@_handle_errors
def readiness(technician_id: int):
    actor = g.current_user
    actor_role = (actor.role or '').lower()
    if actor_role != 'admin' and actor.id != technician_id:
        return api_error("Forbidden: cannot view another technician's compliance status", status_code=403)
    res = AcademyOpsService.get_technician_readiness(technician_id)
    return api_success(data=res)
