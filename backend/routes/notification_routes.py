"""
FIXCONNECT - Notification & Trilingual Communication Routes (/api/notifications)
Serves database notifications, unread counters, persisted channel/language preferences
(en/te/hi), and localized booking milestone dispatch logs. ZERO Firebase dependencies.
"""

from flask import Blueprint, request, g
from backend.extensions import db
from backend.models.comms import NotificationPreference, CommunicationDispatchLog  # noqa: F401
from backend.services.notification_service import NotificationService
from backend.services.customer_notification_dispatcher import customer_notification_dispatcher
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required, roles_required

notification_bp = Blueprint('notifications', __name__, url_prefix='/api/notifications')


@notification_bp.route('', methods=['GET'])
@login_required
def get_notifications():
    unread_only = request.args.get('unread', 'false').lower() == 'true'
    notifs = NotificationService.get_user_notifications(g.current_user.id, unread_only)
    return api_success(data=notifs)


@notification_bp.route('/unread-count', methods=['GET'])
@login_required
def get_unread_count():
    count = NotificationService.get_unread_count(g.current_user.id)
    return api_success(data={'unread_count': count})


@notification_bp.route('/<int:notif_id>/read', methods=['PUT'])
@login_required
def mark_as_read(notif_id):
    success = NotificationService.mark_as_read(notif_id, g.current_user.id)
    if not success:
        return api_error("Notification not found", status_code=404)
    return api_success(message="Marked as read")


@notification_bp.route('/read-all', methods=['PUT'])
@login_required
def mark_all_as_read():
    count = NotificationService.mark_all_as_read(g.current_user.id)
    return api_success(message=f"Marked {count} notifications as read")


@notification_bp.route('/preferences', methods=['GET', 'PUT'])
@login_required
def manage_notification_preferences():
    """Reads or updates user's preferred language (en/te/hi) and channel opt-ins."""
    if request.method == 'GET':
        prefs = customer_notification_dispatcher.get_or_create_preferences(g.current_user.id)
        return api_success(data=prefs)

    data = request.get_json(silent=True) or {}
    ok, result = customer_notification_dispatcher.update_preferences(g.current_user.id, data)
    if not ok:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Notification preferences saved.")


@notification_bp.route('/dispatch-milestone', methods=['POST'])
@roles_required('ADMIN', 'TECHNICIAN')
def dispatch_milestone_communication():
    """Dispatches a localized milestone communication honoring user preferences."""
    data = request.get_json(silent=True) or {}
    try:
        target_user_id = int(data.get('user_id'))
    except (TypeError, ValueError):
        return api_error("Valid target user_id is required.", status_code=400)

    event_code = str(data.get('event_code') or '').strip().upper()
    params = data.get('params') or {}
    booking_id = data.get('booking_id')
    language_override = data.get('language')
    channels = data.get('channels')
    link_url = data.get('link_url')

    if not event_code or not isinstance(params, dict):
        return api_error("event_code and params object are required.", status_code=400)

    ok, result = customer_notification_dispatcher.dispatch_for_user(
        user_id=target_user_id,
        event_code=event_code,
        params=params,
        booking_id=booking_id,
        language_override=language_override,
        channels=channels,
        link_url=link_url,
    )
    if not ok:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Milestone notification dispatched.", status_code=201)


@notification_bp.route('/dispatch-logs', methods=['GET'])
@login_required
def list_dispatch_logs():
    """Returns audit log of trilingual communications for current user or all (admin)."""
    limit = min(100, max(1, request.args.get('limit', 50, type=int)))
    target_user_id = None if g.current_user.role == 'ADMIN' else g.current_user.id
    logs = customer_notification_dispatcher.list_dispatch_logs(user_id=target_user_id, limit=limit)
    return api_success(data=logs)
