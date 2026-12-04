"""
FIXCONNECT - Partner Integrations, Webhooks & ERP Sync ORM Models
"""

from datetime import datetime, timezone
import json
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


PARTNER_TYPES = (
    'OEM_WARRANTY',
    'INSURER',
    'B2B_ENTERPRISE',
    'PAYMENT_PSP',
    'LOGISTICS_3PL',
    'ERP_CONNECTOR',
)
CLIENT_STATUSES = ('ACTIVE', 'SUSPENDED', 'REVOKED')
WEBHOOK_EVENT_TYPES = (
    'BOOKING_COMPLETED',
    'INVOICE_ISSUED',
    'WARRANTY_CLAIM_UPDATED',
    'RMA_APPROVED',
    'PAYOUT_SETTLED',
)
DELIVERY_STATUSES = ('PENDING', 'DELIVERED', 'RETRYING', 'DLQ')
ERP_TARGETS = ('TALLY_PRIME', 'ZOHO_BOOKS', 'SAP_BUSINESS_ONE')
ERP_DIRECTIONS = ('OUTBOUND_LEDGER', 'OUTBOUND_INVOICE', 'INBOUND_COA')
ERP_FORMATS = ('TALLY_XML', 'ZOHO_JSON', 'UBL_JSON')
ERP_JOB_STATUSES = ('QUEUED', 'PUSHED', 'ACKNOWLEDGED', 'FAILED')


class PartnerIntegrationClient(db.Model):
    __tablename__ = 'hub_partner_clients'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    client_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    partner_name = db.Column(db.String(120), nullable=False)
    partner_type = db.Column(db.Enum(*PARTNER_TYPES, name='hub_partner_types'), nullable=False, index=True)
    key_prefix = db.Column(db.String(20), nullable=False, index=True)
    key_hash = db.Column(db.String(64), nullable=False, unique=True)
    scopes_json = db.Column(db.Text, nullable=False, default='[]')
    rate_limit_per_min = db.Column(db.Integer, nullable=False, default=120)
    status = db.Column(db.Enum(*CLIENT_STATUSES, name='hub_client_statuses'), nullable=False, default='ACTIVE', index=True)
    expires_at = db.Column(db.DateTime, nullable=True)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    webhooks = db.relationship('WebhookEndpoint', backref='client', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'client_code': self.client_code,
            'partner_name': self.partner_name,
            'partner_type': self.partner_type,
            'key_prefix': self.key_prefix,
            'scopes': json.loads(self.scopes_json or '[]'),
            'rate_limit_per_min': self.rate_limit_per_min,
            'status': self.status,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class WebhookEndpoint(db.Model):
    __tablename__ = 'hub_webhook_endpoints'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    endpoint_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    client_id = db.Column(
        db.Integer,
        db.ForeignKey('hub_partner_clients.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    target_url = db.Column(db.String(255), nullable=False)
    signing_secret_hash = db.Column(db.String(64), nullable=False)
    signing_secret_preview = db.Column(db.String(24), nullable=False)
    subscribed_events_json = db.Column(db.Text, nullable=False, default='[]')
    max_retries = db.Column(db.Integer, nullable=False, default=5)
    active = db.Column(db.Boolean, nullable=False, default=True)
    consecutive_failures = db.Column(db.Integer, nullable=False, default=0)
    circuit_open_until = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    deliveries = db.relationship('WebhookDeliveryLog', backref='endpoint', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'endpoint_ref': self.endpoint_ref,
            'client_id': self.client_id,
            'target_url': self.target_url,
            'signing_secret_preview': self.signing_secret_preview,
            'subscribed_events': json.loads(self.subscribed_events_json or '[]'),
            'max_retries': self.max_retries,
            'active': self.active,
            'consecutive_failures': self.consecutive_failures,
            'circuit_open_until': self.circuit_open_until.isoformat() if self.circuit_open_until else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class WebhookDeliveryLog(db.Model):
    __tablename__ = 'hub_webhook_deliveries'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    delivery_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    endpoint_id = db.Column(
        db.Integer,
        db.ForeignKey('hub_webhook_endpoints.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    event_type = db.Column(db.Enum(*WEBHOOK_EVENT_TYPES, name='hub_webhook_event_types'), nullable=False, index=True)
    idempotency_key = db.Column(db.String(80), unique=True, nullable=False, index=True)
    payload_json = db.Column(db.Text, nullable=False)
    hmac_signature = db.Column(db.String(128), nullable=False)
    attempt_count = db.Column(db.Integer, nullable=False, default=0)
    http_status = db.Column(db.Integer, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    status = db.Column(db.Enum(*DELIVERY_STATUSES, name='hub_delivery_statuses'), nullable=False, default='PENDING', index=True)
    next_retry_at = db.Column(db.DateTime, nullable=True)
    delivered_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'delivery_ref': self.delivery_ref,
            'endpoint_id': self.endpoint_id,
            'event_type': self.event_type,
            'idempotency_key': self.idempotency_key,
            'hmac_signature': self.hmac_signature,
            'attempt_count': self.attempt_count,
            'http_status': self.http_status,
            'error_message': self.error_message,
            'status': self.status,
            'next_retry_at': self.next_retry_at.isoformat() if self.next_retry_at else None,
            'delivered_at': self.delivered_at.isoformat() if self.delivered_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ERPSyncJob(db.Model):
    __tablename__ = 'hub_erp_sync_jobs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    sync_ref = db.Column(db.String(48), unique=True, nullable=False, index=True)
    erp_target = db.Column(db.Enum(*ERP_TARGETS, name='hub_erp_targets'), nullable=False, index=True)
    sync_direction = db.Column(db.Enum(*ERP_DIRECTIONS, name='hub_erp_directions'), nullable=False)
    entity_type = db.Column(db.String(40), nullable=False)
    entity_id = db.Column(db.String(64), nullable=False, index=True)
    payload_format = db.Column(db.Enum(*ERP_FORMATS, name='hub_erp_formats'), nullable=False)
    formatted_payload = db.Column(db.Text, nullable=False)
    status = db.Column(db.Enum(*ERP_JOB_STATUSES, name='hub_erp_job_statuses'), nullable=False, default='QUEUED', index=True)
    external_doc_id = db.Column(db.String(80), nullable=True)
    error_details = db.Column(db.Text, nullable=True)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    synced_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'sync_ref': self.sync_ref,
            'erp_target': self.erp_target,
            'sync_direction': self.sync_direction,
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'payload_format': self.payload_format,
            'formatted_payload': self.formatted_payload,
            'status': self.status,
            'external_doc_id': self.external_doc_id,
            'error_details': self.error_details,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'synced_at': self.synced_at.isoformat() if self.synced_at else None,
        }
