"""
FIXCONNECT - Internal Notification Service
Database-driven event dispatch. Strictly ZERO external push services (No Firebase).
"""

from datetime import datetime
from backend.extensions import db
from backend.models import Notification


class NotificationService:

    @staticmethod
    def send_notification(user_id: int, title: str, message: str, notification_type: str = "GENERAL", link_url: str = None) -> Notification:
        """Dispatches an internal database notification."""
        notif = Notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            link_url=link_url,
            is_read=False,
            created_at=datetime.utcnow()
        )
        db.session.add(notif)
        db.session.commit()
        return notif

    @staticmethod
    def get_user_notifications(user_id: int, unread_only: bool = False):
        """Retrieves user notifications sorted by newest first."""
        query = Notification.query.filter_by(user_id=user_id)
        if unread_only:
            query = query.filter_by(is_read=False)
        return [n.to_dict() for n in query.order_by(Notification.created_at.desc()).all()]

    @staticmethod
    def mark_as_read(notification_id: int, user_id: int) -> bool:
        """Marks a notification as read."""
        notif = Notification.query.filter_by(id=notification_id, user_id=user_id).first()
        if notif:
            notif.is_read = True
            db.session.commit()
            return True
        return False

    @staticmethod
    def mark_all_as_read(user_id: int) -> int:
        """Marks all notifications for a user as read."""
        count = Notification.query.filter_by(user_id=user_id, is_read=False).update({'is_read': True})
        db.session.commit()
        return count

    @staticmethod
    def get_unread_count(user_id: int) -> int:
        """Returns the number of unread notifications for a user."""
        return Notification.query.filter_by(user_id=user_id, is_read=False).count()
