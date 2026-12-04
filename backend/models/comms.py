"""
FIXCONNECT - Customer Notification Preferences & Communication Dispatch Log ORM Models
Persists trilingual language preferences (en/te/hi), per-channel opt-ins, and
audit logs for all rendered notification deliveries across booking milestones.
"""

from datetime import datetime
from backend.extensions import db


class NotificationPreference(db.Model):
    __tablename__ = 'notification_preferences'

    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    preferred_language = db.Column(db.String(10), nullable=False, default='en')
    in_app_enabled = db.Column(db.Boolean, nullable=False, default=True)
    sms_sim_enabled = db.Column(db.Boolean, nullable=False, default=True)
    whatsapp_sim_enabled = db.Column(db.Boolean, nullable=False, default=True)
    quiet_hours_start = db.Column(db.String(10))
    quiet_hours_end = db.Column(db.String(10))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'user_id': self.user_id,
            'preferred_language': self.preferred_language,
            'in_app_enabled': bool(self.in_app_enabled),
            'sms_sim_enabled': bool(self.sms_sim_enabled),
            'whatsapp_sim_enabled': bool(self.whatsapp_sim_enabled),
            'quiet_hours_start': self.quiet_hours_start,
            'quiet_hours_end': self.quiet_hours_end,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class CommunicationDispatchLog(db.Model):
    __tablename__ = 'communication_dispatch_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    booking_id = db.Column(db.String(40), index=True)
    event_code = db.Column(db.String(50), nullable=False, index=True)
    channel = db.Column(db.String(30), nullable=False)
    language = db.Column(db.String(10), nullable=False, default='en')
    rendered_message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), nullable=False, default='DELIVERED')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'booking_id': self.booking_id,
            'event_code': self.event_code,
            'channel': self.channel,
            'language': self.language,
            'rendered_message': self.rendered_message,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
