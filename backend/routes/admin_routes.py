"""
FIXCONNECT - Admin Operations Console Routes (/api/admin)
Powers operations dashboard, verification queue, customer/technician governance, and knowledge base.
"""

from flask import Blueprint, request, g
from backend.models import Customer, Technician, Booking, Complaint, DeviceCategory, Problem, Solution, User
from backend.services.admin_service import AdminService
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import admin_required
from backend.extensions import db

admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')


@admin_bp.route('/dashboard', methods=['GET'])
@admin_required
def get_admin_dashboard():
    kpis = AdminService.get_dashboard_kpis()
    recent_bookings = Booking.query.order_by(Booking.created_at.desc()).limit(8).all()
    open_complaints = Complaint.query.filter(Complaint.status.in_(['OPEN', 'INVESTIGATING'])).limit(5).all()

    return api_success(data={
        'kpis': kpis,
        'recent_bookings': [b.to_dict() for b in recent_bookings],
        'open_complaints': [c.to_dict() for c in open_complaints]
    })


@admin_bp.route('/customers', methods=['GET'])
@admin_required
def get_all_customers():
    customers = Customer.query.order_by(Customer.created_at.desc()).all()
    return api_success(data=[c.to_dict() for c in customers])


@admin_bp.route('/technicians', methods=['GET'])
@admin_required
def get_all_technicians():
    technicians = Technician.query.order_by(Technician.created_at.desc()).all()
    return api_success(data=[t.to_dict() for t in technicians])


@admin_bp.route('/technicians/<int:tech_id>/verify', methods=['POST'])
@admin_required
def verify_technician(tech_id):
    data = request.get_json() or {}
    approve = data.get('approve', True)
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
    success, msg = AdminService.set_technician_status(tech_id, status)
    if not success:
        return api_error(message=msg, status_code=400)
    return api_success(message=msg)


@admin_bp.route('/knowledge-base', methods=['GET'])
@admin_required
def get_knowledge_base():
    categories = DeviceCategory.query.all()
    problems = Problem.query.all()
    return api_success(data={
        'categories': [c.to_dict() for c in categories],
        'problems': [p.to_dict() for p in problems]
    })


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

