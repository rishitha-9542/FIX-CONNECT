"""
FIXCONNECT - Support Desk REST Blueprint (/api/support)
Provides omnichannel requester endpoints and admin triage/escalation workbench endpoints.
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success
from backend.domains.support_desk.analytics import get_overview_metrics
from backend.domains.support_desk.service import SupportDeskService
from backend.domains.support_desk.sla_timer import check_and_mark_sla_breaches
from backend.domains.support_desk.validators import SupportDeskError

support_desk_bp = Blueprint('support_desk', __name__, url_prefix='/api/support')


def _handle_domain_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SupportDeskError as exc:
            return api_error(exc.message, errors=exc.errors, status_code=exc.status_code)
    return wrapper


# ---------------------------------------------------------------------------
# Requester Endpoints (@login_required)
# ---------------------------------------------------------------------------

@support_desk_bp.route('/tickets', methods=['POST'])
@login_required
@_handle_domain_errors
def create_ticket():
    payload = request.get_json(silent=True) or {}
    ticket = SupportDeskService.create_ticket(g.current_user, payload)
    return api_success(data=ticket, message="Support ticket created successfully", status_code=201)


@support_desk_bp.route('/tickets/my', methods=['GET'])
@login_required
@_handle_domain_errors
def list_my_tickets():
    status_filter = request.args.get('status')
    tickets = SupportDeskService.list_my_tickets(g.current_user, status_filter=status_filter)
    return api_success(data={'tickets': tickets, 'count': len(tickets)})


@support_desk_bp.route('/tickets/<int:ticket_id>', methods=['GET'])
@login_required
@_handle_domain_errors
def get_ticket_detail(ticket_id: int):
    ticket = SupportDeskService.get_ticket_detail(ticket_id, g.current_user)
    return api_success(data=ticket)


@support_desk_bp.route('/tickets/<int:ticket_id>/comments', methods=['POST'])
@login_required
@_handle_domain_errors
def add_ticket_comment(ticket_id: int):
    payload = request.get_json(silent=True) or {}
    comment = SupportDeskService.add_comment(ticket_id, g.current_user, payload)
    return api_success(data=comment, message="Comment posted successfully", status_code=201)


@support_desk_bp.route('/tickets/<int:ticket_id>/reopen', methods=['POST'])
@login_required
@_handle_domain_errors
def reopen_ticket(ticket_id: int):
    payload = request.get_json(silent=True) or {}
    ticket = SupportDeskService.reopen_ticket(
        ticket_id,
        g.current_user,
        reason=payload.get('reason'),
    )
    return api_success(data=ticket, message="Ticket reopened successfully")


@support_desk_bp.route('/tickets/<int:ticket_id>/csat', methods=['POST'])
@login_required
@_handle_domain_errors
def submit_ticket_csat(ticket_id: int):
    payload = request.get_json(silent=True) or {}
    ticket = SupportDeskService.submit_csat(
        ticket_id,
        g.current_user,
        score=payload.get('score'),
        feedback=payload.get('feedback'),
    )
    return api_success(data=ticket, message="Thank you for your support rating")


# ---------------------------------------------------------------------------
# Admin / Agent Workbench Endpoints (@admin_required)
# ---------------------------------------------------------------------------

@support_desk_bp.route('/tickets', methods=['GET'])
@admin_required
@_handle_domain_errors
def list_all_tickets():
    filters = {
        'status': request.args.get('status'),
        'queue': request.args.get('queue'),
        'queue_name': request.args.get('queue_name'),
        'priority': request.args.get('priority'),
        'category': request.args.get('category'),
        'sla_breached': request.args.get('sla_breached'),
        'search': request.args.get('search'),
    }
    tickets = SupportDeskService.list_all_tickets(filters=filters)
    return api_success(data={'tickets': tickets, 'count': len(tickets)})


@support_desk_bp.route('/tickets/<int:ticket_id>/assign', methods=['POST'])
@admin_required
@_handle_domain_errors
def assign_ticket(ticket_id: int):
    payload = request.get_json(silent=True) or {}
    ticket = SupportDeskService.assign_ticket(
        ticket_id,
        g.current_user,
        agent_user_id=payload.get('agent_user_id'),
    )
    return api_success(data=ticket, message="Ticket assigned successfully")


@support_desk_bp.route('/tickets/<int:ticket_id>/auto-assign', methods=['POST'])
@admin_required
@_handle_domain_errors
def auto_assign_ticket(ticket_id: int):
    payload = request.get_json(silent=True) or {}
    candidate_ids = payload.get('candidate_agent_ids')
    ticket = SupportDeskService.auto_assign_ticket(
        ticket_id,
        g.current_user,
        candidate_agent_ids=candidate_ids,
    )
    return api_success(data=ticket, message="Ticket auto-assigned via balanced workload")


@support_desk_bp.route('/tickets/<int:ticket_id>/status', methods=['PATCH'])
@admin_required
@_handle_domain_errors
def update_ticket_status(ticket_id: int):
    payload = request.get_json(silent=True) or {}
    ticket = SupportDeskService.update_status(
        ticket_id,
        g.current_user,
        new_status=payload.get('status'),
        note=payload.get('note'),
    )
    return api_success(data=ticket, message="Ticket status updated")


@support_desk_bp.route('/tickets/<int:ticket_id>/escalate', methods=['POST'])
@admin_required
@_handle_domain_errors
def escalate_ticket(ticket_id: int):
    payload = request.get_json(silent=True) or {}
    ticket = SupportDeskService.escalate_ticket(
        ticket_id,
        g.current_user,
        reason=payload.get('reason'),
        target_queue=payload.get('target_queue'),
    )
    return api_success(data=ticket, message="Ticket escalated to L2 priority queue")


@support_desk_bp.route('/macros', methods=['GET'])
@admin_required
@_handle_domain_errors
def list_macros():
    category = request.args.get('category')
    language = request.args.get('language')
    active_only = str(request.args.get('active_only', 'true')).lower() != 'false'
    macros = SupportDeskService.list_macros(
        category=category,
        language=language,
        active_only=active_only,
    )
    return api_success(data={'macros': macros, 'count': len(macros)})


@support_desk_bp.route('/macros', methods=['POST'])
@admin_required
@_handle_domain_errors
def create_macro():
    payload = request.get_json(silent=True) or {}
    macro = SupportDeskService.create_macro(g.current_user, payload)
    return api_success(data=macro, message="Canned response macro created", status_code=201)


@support_desk_bp.route('/tickets/<int:ticket_id>/apply-macro/<int:macro_id>', methods=['POST'])
@admin_required
@_handle_domain_errors
def apply_macro(ticket_id: int, macro_id: int):
    payload = request.get_json(silent=True) or {}
    result = SupportDeskService.apply_macro_to_ticket(
        ticket_id=ticket_id,
        macro_id=macro_id,
        admin_user=g.current_user,
        variables=payload.get('variables'),
        is_internal=bool(payload.get('is_internal', False)),
    )
    return api_success(data=result, message="Macro applied to ticket", status_code=201)


@support_desk_bp.route('/jobs/check-sla-breaches', methods=['POST'])
@admin_required
@_handle_domain_errors
def run_sla_breach_check():
    result = check_and_mark_sla_breaches(actor_user_id=g.current_user.id)
    return api_success(data=result, message="SLA breach scan completed")


@support_desk_bp.route('/analytics/overview', methods=['GET'])
@admin_required
@_handle_domain_errors
def analytics_overview():
    queue_name = request.args.get('queue') or request.args.get('queue_name')
    metrics = get_overview_metrics(queue_name=queue_name)
    return api_success(data=metrics)
