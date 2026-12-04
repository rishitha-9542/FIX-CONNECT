"""
FIXCONNECT - Scheduled Exports & Executive Briefing ORM Models
Tables are strictly prefixed with `exp_`.
"""

from datetime import datetime, timezone
import json

from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


DATASET_KEYS = (
    'BOOKINGS_LEDGER',
    'GST_REVENUE',
    'TECH_PRODUCTIVITY',
    'PARTS_VALUATION',
    'WARRANTY_CLAIMS',
)
CADENCES = ('DAILY_0800', 'WEEKLY_MON', 'MONTHLY_1ST')
OUTPUT_FORMATS = ('CSV', 'JSON', 'EXECUTIVE_SUMMARY')
ARTIFACT_STATUSES = ('QUEUED', 'READY', 'FAILED', 'EXPIRED')


class SavedReportFilter(db.Model):
    """Reusable dataset + filter parameter definition for scheduled and ad-hoc exports."""

    __tablename__ = 'exp_saved_filters'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    filter_code = db.Column(db.String(64), unique=True, nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    dataset_key = db.Column(db.Enum(*DATASET_KEYS, name='exp_dataset_keys'), nullable=False, index=True)
    filter_params_json = db.Column(db.Text, nullable=False, default='{}')
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    jobs = db.relationship(
        'ScheduledBriefingJob',
        backref='report_filter',
        lazy=True,
    )

    def get_filter_params(self) -> dict:
        try:
            parsed = json.loads(self.filter_params_json or '{}')
            return parsed if isinstance(parsed, dict) else {}
        except (TypeError, ValueError):
            return {}

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'filter_code': self.filter_code,
            'name': self.name,
            'dataset_key': self.dataset_key,
            'filter_params': self.get_filter_params(),
            'created_by_user_id': self.created_by_user_id,
            'active': bool(self.active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ScheduledBriefingJob(db.Model):
    """Recurring briefing schedule linked to a SavedReportFilter."""

    __tablename__ = 'exp_scheduled_jobs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    schedule_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    filter_id = db.Column(
        db.Integer,
        db.ForeignKey('exp_saved_filters.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )
    cadence = db.Column(db.Enum(*CADENCES, name='exp_cadences'), nullable=False, index=True)
    output_format = db.Column(db.Enum(*OUTPUT_FORMATS, name='exp_output_formats'), nullable=False, index=True)
    recipients_json = db.Column(db.Text, nullable=False, default='[]')
    next_run_at = db.Column(db.DateTime, nullable=False, index=True)
    last_run_at = db.Column(db.DateTime, nullable=True)
    active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    artifacts = db.relationship(
        'AsyncExportArtifact',
        backref='schedule',
        lazy=True,
    )

    def get_recipients(self) -> list[str]:
        try:
            parsed = json.loads(self.recipients_json or '[]')
            return parsed if isinstance(parsed, list) else []
        except (TypeError, ValueError):
            return []

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'schedule_ref': self.schedule_ref,
            'name': self.name,
            'filter_id': self.filter_id,
            'filter_code': self.report_filter.filter_code if self.report_filter else None,
            'dataset_key': self.report_filter.dataset_key if self.report_filter else None,
            'cadence': self.cadence,
            'output_format': self.output_format,
            'recipients': self.get_recipients(),
            'next_run_at': self.next_run_at.isoformat() if self.next_run_at else None,
            'last_run_at': self.last_run_at.isoformat() if self.last_run_at else None,
            'active': bool(self.active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class AsyncExportArtifact(db.Model):
    """Persisted export artifact with SHA-256 integrity digest and HMAC-signed expiring download token."""

    __tablename__ = 'exp_export_artifacts'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    job_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    schedule_id = db.Column(
        db.Integer,
        db.ForeignKey('exp_scheduled_jobs.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    dataset_key = db.Column(db.Enum(*DATASET_KEYS, name='exp_artifact_dataset_keys'), nullable=False, index=True)
    output_format = db.Column(db.Enum(*OUTPUT_FORMATS, name='exp_artifact_output_formats'), nullable=False)
    row_count = db.Column(db.Integer, nullable=False, default=0)
    file_size_bytes = db.Column(db.Integer, nullable=False, default=0)
    content_sha256 = db.Column(db.String(64), nullable=True)
    signed_token = db.Column(db.String(255), nullable=True, index=True)
    token_expires_at = db.Column(db.DateTime, nullable=True)
    content_body = db.Column(db.Text, nullable=True)
    status = db.Column(
        db.Enum(*ARTIFACT_STATUSES, name='exp_artifact_statuses'),
        nullable=False,
        default='QUEUED',
        index=True,
    )
    requested_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    completed_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self, include_content: bool = False) -> dict:
        now = _utcnow()
        is_expired = bool(
            self.status == 'EXPIRED'
            or (self.token_expires_at is not None and now > self.token_expires_at)
        )
        download_url = None
        if self.status == 'READY' and self.signed_token:
            download_url = f"/api/scheduled-exports/jobs/{self.id}/download?token={self.signed_token}"

        payload = {
            'id': self.id,
            'job_ref': self.job_ref,
            'schedule_id': self.schedule_id,
            'dataset_key': self.dataset_key,
            'output_format': self.output_format,
            'row_count': int(self.row_count or 0),
            'file_size_bytes': int(self.file_size_bytes or 0),
            'content_sha256': self.content_sha256,
            'signed_token': self.signed_token,
            'token_expires_at': self.token_expires_at.isoformat() if self.token_expires_at else None,
            'is_token_expired': is_expired,
            'download_url': download_url,
            'status': self.status,
            'requested_by_user_id': self.requested_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
        }
        if include_content:
            payload['content_body'] = self.content_body
        return payload
