"""
FIXCONNECT - Integrations Hub Service (Partner Keys, Webhook Dispatch/DLQ, ERP Sync)
"""

from datetime import datetime, timedelta, timezone
import hashlib
import json
import secrets
import time
import uuid
from typing import Any, Dict, List, Optional

from backend.extensions import db
from backend.domains.integrations_hub.hmac_and_erp_engine import (
    CIRCUIT_FAILURE_THRESHOLD,
    compute_next_retry,
    format_tally_prime_xml,
    format_zoho_books_json,
    generate_partner_api_key,
    sign_webhook_payload,
)
from backend.domains.integrations_hub.models import (
    ERPSyncJob,
    PartnerIntegrationClient,
    WebhookDeliveryLog,
    WebhookEndpoint,
)
from backend.domains.integrations_hub.validators import (
    IntegrationsHubError,
    validate_erp_sync_payload,
    validate_partner_client_payload,
    validate_webhook_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class IntegrationsHubService:
    """Transactional service managing partner API credentials, HMAC webhook pipelines & ERP adapters."""

    @staticmethod
    def create_partner_client(payload: Dict[str, Any], *, actor_user_id: int) -> Dict[str, Any]:
        clean = validate_partner_client_payload(payload)
        plaintext, prefix, digest = generate_partner_api_key()
        client = PartnerIntegrationClient(
            client_code=_gen_ref('PTR'),
            partner_name=clean['partner_name'],
            partner_type=clean['partner_type'],
            key_prefix=prefix,
            key_hash=digest,
            scopes_json=json.dumps(clean['scopes']),
            rate_limit_per_min=clean['rate_limit_per_min'],
            status='ACTIVE',
            expires_at=_utcnow() + timedelta(days=365),
            created_by_user_id=actor_user_id,
        )
        db.session.add(client)
        db.session.commit()
        data = client.to_dict()
        data['api_key_once'] = plaintext
        return data

    @staticmethod
    def rotate_client_key(client_id: int) -> Dict[str, Any]:
        client = db.session.get(PartnerIntegrationClient, client_id)
        if not client:
            raise IntegrationsHubError("Partner client not found", status_code=404)
        if client.status == 'REVOKED':
            raise IntegrationsHubError("Cannot rotate key of a REVOKED partner client", status_code=409)

        plaintext, prefix, digest = generate_partner_api_key()
        client.key_prefix = prefix
        client.key_hash = digest
        client.expires_at = _utcnow() + timedelta(days=365)
        db.session.commit()
        data = client.to_dict()
        data['api_key_once'] = plaintext
        return data

    @staticmethod
    def revoke_client(client_id: int) -> Dict[str, Any]:
        client = db.session.get(PartnerIntegrationClient, client_id)
        if not client:
            raise IntegrationsHubError("Partner client not found", status_code=404)
        client.status = 'REVOKED'
        for wh in client.webhooks:
            wh.active = False
        db.session.commit()
        return client.to_dict()

    @staticmethod
    def list_clients() -> List[Dict[str, Any]]:
        rows = PartnerIntegrationClient.query.order_by(PartnerIntegrationClient.created_at.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def register_webhook(payload: Dict[str, Any]) -> Dict[str, Any]:
        clean = validate_webhook_payload(payload)
        client = db.session.get(PartnerIntegrationClient, clean['client_id'])
        if not client or client.status != 'ACTIVE':
            raise IntegrationsHubError("Active partner client not found", status_code=404)

        raw_secret = f"whsec_{secrets.token_urlsafe(24)}"
        secret_hash = hashlib.sha256(raw_secret.encode('utf-8')).hexdigest()
        preview = f"{raw_secret[:10]}...{raw_secret[-4:]}"

        endpoint = WebhookEndpoint(
            endpoint_ref=_gen_ref('WH'),
            client_id=client.id,
            target_url=clean['target_url'],
            signing_secret_hash=secret_hash,
            signing_secret_preview=preview,
            subscribed_events_json=json.dumps(clean['subscribed_events']),
            max_retries=clean['max_retries'],
            active=True,
        )
        db.session.add(endpoint)
        db.session.commit()
        data = endpoint.to_dict()
        data['signing_secret_once'] = raw_secret
        return data

    @staticmethod
    def list_webhooks() -> List[Dict[str, Any]]:
        rows = WebhookEndpoint.query.order_by(WebhookEndpoint.created_at.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def dispatch_webhook_event(endpoint_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        endpoint = db.session.get(WebhookEndpoint, endpoint_id)
        if not endpoint or not endpoint.active:
            raise IntegrationsHubError("Active webhook endpoint not found", status_code=404)

        now = _utcnow()
        if endpoint.circuit_open_until and endpoint.circuit_open_until > now:
            raise IntegrationsHubError("Webhook circuit breaker is currently open", status_code=429)

        event_type = str(payload.get('event_type') or '').strip().upper()
        subscribed = json.loads(endpoint.subscribed_events_json or '[]')
        if event_type not in subscribed:
            raise IntegrationsHubError(f"Endpoint is not subscribed to '{event_type}'")

        idem_key = str(payload.get('idempotency_key') or '').strip() or _gen_ref('IDEM')
        existing = WebhookDeliveryLog.query.filter_by(idempotency_key=idem_key).first()
        if existing:
            raise IntegrationsHubError(f"Duplicate idempotency_key '{idem_key}'", status_code=409)

        event_body = payload.get('payload') if isinstance(payload.get('payload'), dict) else {'data': payload.get('payload')}
        canonical_json, signature = sign_webhook_payload(
            endpoint.signing_secret_hash,
            {'event_type': event_type, 'idempotency_key': idem_key, 'data': event_body},
            int(time.time()),
        )

        # Simulate deterministic delivery outcome unless caller marks simulated_http_status
        sim_http = int(payload.get('simulated_http_status') or 200)
        log = WebhookDeliveryLog(
            delivery_ref=_gen_ref('DLV'),
            endpoint_id=endpoint.id,
            event_type=event_type,
            idempotency_key=idem_key,
            payload_json=canonical_json,
            hmac_signature=signature,
            attempt_count=1,
            http_status=sim_http,
        )

        if 200 <= sim_http < 300:
            log.status = 'DELIVERED'
            log.delivered_at = now
            endpoint.consecutive_failures = 0
        else:
            endpoint.consecutive_failures += 1
            if endpoint.consecutive_failures >= CIRCUIT_FAILURE_THRESHOLD:
                endpoint.circuit_open_until = now + timedelta(minutes=15)
            status, next_at = compute_next_retry(log.attempt_count, endpoint.max_retries, now)
            log.status = status
            log.next_retry_at = next_at
            log.error_message = f"Remote endpoint responded HTTP {sim_http}"

        db.session.add(log)
        db.session.commit()
        return log.to_dict()

    @staticmethod
    def retry_delivery(delivery_id: int, *, force_success: bool = True) -> Dict[str, Any]:
        log = db.session.get(WebhookDeliveryLog, delivery_id)
        if not log:
            raise IntegrationsHubError("Webhook delivery log not found", status_code=404)
        if log.status == 'DELIVERED':
            raise IntegrationsHubError("Delivery already marked DELIVERED", status_code=409)

        endpoint = db.session.get(WebhookEndpoint, log.endpoint_id)
        now = _utcnow()
        log.attempt_count += 1
        if force_success:
            log.status = 'DELIVERED'
            log.http_status = 200
            log.delivered_at = now
            log.next_retry_at = None
            log.error_message = None
            if endpoint:
                endpoint.consecutive_failures = 0
                endpoint.circuit_open_until = None
        else:
            status, next_at = compute_next_retry(log.attempt_count, endpoint.max_retries if endpoint else 5, now)
            log.status = status
            log.next_retry_at = next_at
            log.http_status = 502
            log.error_message = "Retry failed with HTTP 502"

        db.session.commit()
        return log.to_dict()

    @staticmethod
    def list_deliveries(*, status: Optional[str] = None) -> List[Dict[str, Any]]:
        query = WebhookDeliveryLog.query
        if status:
            query = query.filter_by(status=status.upper())
        rows = query.order_by(WebhookDeliveryLog.created_at.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def create_erp_sync_job(payload: Dict[str, Any], *, actor_user_id: int) -> Dict[str, Any]:
        clean = validate_erp_sync_payload(payload)
        if clean['erp_target'] == 'TALLY_PRIME':
            fmt = 'TALLY_XML'
            body = format_tally_prime_xml(
                entity_type=clean['entity_type'],
                entity_id=clean['entity_id'],
                party_name=clean['party_name'],
                voucher_date=clean['voucher_date'],
                taxable_amount=clean['taxable_amount'],
                cgst_amount=clean['cgst_amount'],
                sgst_amount=clean['sgst_amount'],
                igst_amount=clean['igst_amount'],
            )
        else:
            fmt = 'ZOHO_JSON'
            body = format_zoho_books_json(
                entity_id=clean['entity_id'],
                party_name=clean['party_name'],
                voucher_date=clean['voucher_date'],
                taxable_amount=clean['taxable_amount'],
                cgst_amount=clean['cgst_amount'],
                sgst_amount=clean['sgst_amount'],
                igst_amount=clean['igst_amount'],
            )

        job = ERPSyncJob(
            sync_ref=_gen_ref('ERP'),
            erp_target=clean['erp_target'],
            sync_direction=clean['sync_direction'],
            entity_type=clean['entity_type'],
            entity_id=clean['entity_id'],
            payload_format=fmt,
            formatted_payload=body,
            status='QUEUED',
            created_by_user_id=actor_user_id,
        )
        db.session.add(job)
        db.session.commit()
        return job.to_dict()

    @staticmethod
    def acknowledge_erp_job(job_id: int, *, external_doc_id: str) -> Dict[str, Any]:
        job = db.session.get(ERPSyncJob, job_id)
        if not job:
            raise IntegrationsHubError("ERP sync job not found", status_code=404)
        ext = str(external_doc_id or '').strip()
        if not ext:
            raise IntegrationsHubError("external_doc_id is required")
        job.status = 'ACKNOWLEDGED'
        job.external_doc_id = ext[:80]
        job.synced_at = _utcnow()
        db.session.commit()
        return job.to_dict()

    @staticmethod
    def list_erp_jobs() -> List[Dict[str, Any]]:
        rows = ERPSyncJob.query.order_by(ERPSyncJob.created_at.desc()).all()
        return [r.to_dict() for r in rows]
