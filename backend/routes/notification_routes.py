"""
FIXCONNECT - Notification Routes (/api/notifications)
Serves internal database notifications and unread counters.
ZERO Firebase dependencies.
"""

from flask import Blueprint, request, g
from backend.services.notification_service import NotificationService
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import login_required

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
