"""
FIXCONNECT - Customer Chat Ops REST Blueprint (/api/chat-ops)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.customer_chat_ops.service import CustomerChatOpsService
from backend.domains.customer_chat_ops.validators import ChatOpsError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

customer_chat_ops_bp = Blueprint(
    'customer_chat_ops',
    __name__,
    url_prefix='/api/chat-ops',
)


def _handle_cco_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ChatOpsError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@customer_chat_ops_bp.route('/overview', methods=['GET'])
@login_required
@_handle_cco_errors
def get_overview():
    return api_success(data=CustomerChatOpsService.get_overview())


@customer_chat_ops_bp.route('/canned-replies', methods=['POST'])
@admin_required
@_handle_cco_errors
def create_canned_reply():
    payload = request.get_json(silent=True) or {}
    res = CustomerChatOpsService.create_canned_reply(payload)
    return api_success(data=res, message=f"Quick reply {res['reply_code']} saved", status_code=201)


@customer_chat_ops_bp.route('/threads', methods=['POST'])
@login_required
@_handle_cco_errors
def open_thread():
    payload = request.get_json(silent=True) or {}
    res = CustomerChatOpsService.open_thread(
        booking_id=int(payload.get('booking_id', 0)),
        customer_id=int(payload.get('customer_id', 0)),
        priority=payload.get('priority', 'NORMAL'),
    )
    return api_success(data=res, message=f"Thread {res['thread_ref']} opened", status_code=201)


@customer_chat_ops_bp.route('/threads/<int:thread_id>/messages', methods=['POST'])
@login_required
@_handle_cco_errors
def post_message(thread_id):
    payload = request.get_json(silent=True) or {}
    res = CustomerChatOpsService.post_message(
        thread_id=thread_id,
        sender_role=payload.get('sender_role', 'CUSTOMER'),
        sender_id=int(payload.get('sender_id', 1)),
        body_text=payload.get('body_text', ''),
    )
    return api_success(data=res, message="Message posted", status_code=201)


@customer_chat_ops_bp.route('/threads/<int:thread_id>/escalate', methods=['POST'])
@login_required
@_handle_cco_errors
def escalate_thread(thread_id):
    payload = request.get_json(silent=True) or {}
    res = CustomerChatOpsService.escalate_thread(
        thread_id=thread_id,
        trigger_reason=payload.get('trigger_reason', 'Customer SLA escalation'),
        target_role=payload.get('escalated_to_role', 'SUPERVISOR'),
    )
    return api_success(data=res, message="Thread escalated", status_code=201)


@customer_chat_ops_bp.route('/threads/<int:thread_id>/status', methods=['POST'])
@login_required
@_handle_cco_errors
def update_status(thread_id):
    payload = request.get_json(silent=True) or {}
    res = CustomerChatOpsService.update_status(thread_id, payload.get('status', 'RESOLVED'))
    return api_success(data=res, message="Thread status updated")
