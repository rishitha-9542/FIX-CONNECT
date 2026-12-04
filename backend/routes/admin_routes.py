"""
FIXCONNECT - Admin Operations Console Routes (/api/admin)
Powers operations dashboard, verification queue, customer/technician governance,
booking oversight, reliability actions, knowledge base CRUD, and platform settings.
"""

from flask import Blueprint, request, g
from backend.models import Booking, Complaint, DeviceCategory, Problem
from backend.services.admin_service import AdminService
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import admin_required

admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')


@admin_bp.route('/dashboard', methods=['GET'])
@admin_required
def get_admin_dashboard():
    kpis = AdminService.get_dashboard_kpis()
    analytics = AdminService.get_dashboard_analytics()
    recent_bookings = Booking.query.order_by(Booking.created_at.desc()).limit(8).all()
    open_complaints = Complaint.query.filter(Complaint.status.in_(['OPEN', 'INVESTIGATING'])).limit(5).all()

    return api_success(data={
        'kpis': kpis,
        'analytics': analytics,
        'recent_bookings': [b.to_dict() for b in recent_bookings],
        'open_complaints': [c.to_dict() for c in open_complaints]
    })


@admin_bp.route('/customers', methods=['GET'])
@admin_required
def get_all_customers():
    return api_success(data=AdminService.list_customers())


@admin_bp.route('/customers/<int:cust_id>/status', methods=['POST'])
@admin_required
def set_customer_status(cust_id):
    data = request.get_json() or {}
    success, msg = AdminService.set_customer_status(cust_id, data.get('status', 'ACTIVE'), g.current_user.id)
    if not success:
        return api_error(message=msg, status_code=400)
    return api_success(message=msg)


@admin_bp.route('/technicians', methods=['GET'])
@admin_required
def get_all_technicians():
    return api_success(data=AdminService.list_technicians())


@admin_bp.route('/technicians/<int:tech_id>/verify', methods=['POST'])
@admin_required
def verify_technician(tech_id):
    data = request.get_json() or {}
    approve = bool(data.get('approve', True))
    reason = data.get('reason', '')
    success, msg = AdminService.verify_technician(tech_id, g.current_user.id, approve, reason)
    if not success:
        return api_error(message=msg, status_code=400)
    return api_success(message=msg)


@admin_bp.route('/technicians/<int:tech_id>/status', methods=['POST'])
@admin_required
def set_technician_status(tech_id):
    data = request.get_json() or {}
    status = data.get('status', 'ACTIVE')
    success, msg = AdminService.set_technician_status(tech_id, status, g.current_user.id)
    if not success:
        return api_error(message=msg, status_code=400)
    return api_success(message=msg)


@admin_bp.route('/technicians/<int:tech_id>/reliability', methods=['POST'])
@admin_required
def enforce_technician_reliability(tech_id):
    data = request.get_json() or {}
    success, result = AdminService.apply_reliability_action(
        technician_id=tech_id,
        action=data.get('action', 'WARN'),
        penalty_points=data.get('penalty_points', 5),
        reason=data.get('reason', ''),
        admin_id=g.current_user.id,
    )
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Reliability action recorded.")


@admin_bp.route('/bookings', methods=['GET'])
@admin_required
def get_admin_bookings():
    status = request.args.get('status', '')
    payment_status = request.args.get('payment_status', '')
    query_text = request.args.get('q', '')
    bookings = AdminService.list_bookings(status=status, payment_status=payment_status, query_text=query_text)
    return api_success(data={'bookings': bookings, 'total': len(bookings)})


@admin_bp.route('/bookings/<booking_id>/reassign', methods=['POST'])
@admin_required
def reassign_booking(booking_id):
    data = request.get_json() or {}
    tech_id = data.get('technician_id')
    if not tech_id:
        return api_error(message="technician_id is required", status_code=400)
    success, result = AdminService.reassign_booking(booking_id, tech_id, data.get('reason', ''), g.current_user.id)
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Booking reassigned successfully.")


@admin_bp.route('/bookings/<booking_id>/cancel', methods=['POST'])
@admin_required
def cancel_booking_admin(booking_id):
    data = request.get_json() or {}
    success, result = AdminService.cancel_booking(booking_id, data.get('reason', ''), g.current_user.id)
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Booking cancelled by admin.")


@admin_bp.route('/knowledge-base', methods=['GET'])
@admin_required
def get_knowledge_base():
    categories = DeviceCategory.query.all()
    problems = Problem.query.order_by(Problem.id.desc()).all()
    return api_success(data={
        'categories': [c.to_dict() for c in categories],
        'problems': [p.to_dict() for p in problems]
    })


@admin_bp.route('/knowledge-base/problems', methods=['POST'])
@admin_required
def create_knowledge_base_problem():
    data = request.get_json() or {}
    success, result = AdminService.create_kb_problem(data, g.current_user.id)
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Knowledge base symptom rule created.", status_code=201)


@admin_bp.route('/knowledge-base/problems/<int:problem_id>', methods=['DELETE'])
@admin_required
def delete_knowledge_base_problem(problem_id):
    success, msg = AdminService.delete_kb_problem(problem_id, g.current_user.id)
    if not success:
        return api_error(message=msg, status_code=404)
    return api_success(message=msg)


@admin_bp.route('/settings', methods=['GET', 'PUT'])
@admin_required
def manage_platform_settings():
    if request.method == 'GET':
        return api_success(data=AdminService.get_platform_settings())
    data = request.get_json() or {}
    success, result = AdminService.update_platform_settings(data, g.current_user.id)
    if not success:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Platform configuration persisted successfully.")


@admin_bp.route('/ai/stats', methods=['GET'])
@admin_required
def get_ai_stats():
    from backend.services.ai_service import AiService
    stats = AiService.get_admin_ai_stats()
    return api_success(data=stats, message="Admin AI statistics retrieved.")


@admin_bp.route('/ai/retrain', methods=['POST'])
@admin_required
def retrain_ai_model():
    from backend.services.ai_service import AiService
    result = AiService.retrain_model()
    return api_success(data=result, message=result.get('message', 'Retraining initiated.'))

