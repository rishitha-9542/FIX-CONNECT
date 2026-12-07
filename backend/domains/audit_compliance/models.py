"""
FIXCONNECT - Audit Compliance ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class DataRetentionPolicy(db.Model):
    __tablename__ = 'aud_retention_policies'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    policy_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    data_category = db.Column(db.String(48), nullable=False, index=True)
    retention_days = db.Column(db.Integer, nullable=False, default=365)
    purge_action = db.Column(db.String(24), nullable=False, default='ANONYMIZE')
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'policy_code': self.policy_code,
            'data_category': self.data_category,
            'retention_days': self.retention_days,
            'purge_action': self.purge_action,
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class UserConsentReceipt(db.Model):
    __tablename__ = 'aud_consent_receipts'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    consent_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    user_id = db.Column(db.Integer, nullable=False, index=True)
    purpose_code = db.Column(db.String(48), nullable=False, index=True)
    granted = db.Column(db.Boolean, nullable=False, default=True)
    version_tag = db.Column(db.String(24), nullable=False, default='v2.1')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'consent_ref': self.consent_ref,
            'user_id': self.user_id,
            'purpose_code': self.purpose_code,
            'granted': bool(self.granted),
            'version_tag': self.version_tag,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class DataSubjectRequest(db.Model):
    __tablename__ = 'aud_dsar_requests'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    request_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    user_id = db.Column(db.Integer, nullable=False, index=True)
    request_type = db.Column(db.String(24), nullable=False)
    status = db.Column(db.String(32), nullable=False, default='SUBMITTED', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'request_ref': self.request_ref,
            'user_id': self.user_id,
            'request_type': self.request_type,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class RetentionPurgeLog(db.Model):
    __tablename__ = 'aud_purge_executions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    purge_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    policy_id = db.Column(
        db.Integer,
        db.ForeignKey('aud_retention_policies.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )
    records_redacted = db.Column(db.Integer, nullable=False)
    executed_by_admin_id = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'purge_ref': self.purge_ref,
            'policy_id': self.policy_id,
            'records_redacted': self.records_redacted,
            'executed_by_admin_id': self.executed_by_admin_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
