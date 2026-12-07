"""
FIXCONNECT - API Webhook Dispatch Business Service
"""

import json
import uuid

from backend.domains.api_webhook_dispatch.models import (
    WebhookAttemptTrace,
    WebhookDeliveryJob,
    WebhookReplayAudit,
    WebhookSubscriptionEndpoint,
)
from backend.domains.api_webhook_dispatch.validators import (
    MAX_DELIVERY_ATTEMPTS,
    WebhookDispatchError,
    compute_backoff_seconds,
    sign_webhook_payload,
)
from backend.extensions import db


class ApiWebhookDispatchService:

    @staticmethod
    def get_overview() -> dict:
        eps = WebhookSubscriptionEndpoint.query.order_by(WebhookSubscriptionEndpoint.id.desc()).all()
        jobs = WebhookDeliveryJob.query.order_by(WebhookDeliveryJob.id.desc()).limit(50).all()
        return {
            'kpis': {
                'active_endpoints': sum(1 for e in eps if e.is_active),
                'delivered_events': sum(1 for j in jobs if j.status == 'DELIVERED'),
                'retry_scheduled': sum(1 for j in jobs if j.status == 'RETRY_SCHEDULED'),
                'dead_letter_queue': sum(1 for j in jobs if j.status == 'DEAD_LETTER'),
            },
            'endpoints': [e.to_dict() for e in eps],
            'deliveries': [j.to_dict() for j in jobs],
        }

    @staticmethod
    def register_endpoint(partner_name: str, target_url: str, event_topic: str, signing_secret: str | None = None) -> dict:
        if not partner_name or not str(target_url).startswith('http') or not event_topic:
            raise WebhookDispatchError("partner_name, http(s) target_url, and event_topic required", 400)
        ep = WebhookSubscriptionEndpoint(
            endpoint_ref=f"WHK-{uuid.uuid4().hex[:8].upper()}",
            partner_name=str(partner_name).strip()[:80],
            target_url=str(target_url).strip()[:200],
            event_topic=str(event_topic).upper().strip()[:48],
            signing_secret=(signing_secret or uuid.uuid4().hex)[:64],
            is_active=True,
        )
        db.session.add(ep)
        db.session.commit()
        return ep.to_dict()

    @staticmethod
    def dispatch_event(endpoint_id: int, event_topic: str, payload: dict, simulated_http_status: int = 200) -> dict:
        ep = db.session.get(WebhookSubscriptionEndpoint, endpoint_id)
        if not ep or not ep.is_active:
            raise WebhookDispatchError("Active webhook endpoint not found", 404)
        body_json = json.dumps(payload or {}, sort_keys=True)
        sig = sign_webhook_payload(ep.signing_secret, body_json)

        http_code = int(simulated_http_status)
        if 200 <= http_code < 300:
            status = 'DELIVERED'
            backoff = 0
        else:
            status = 'RETRY_SCHEDULED'
            backoff = compute_backoff_seconds(1)

        job = WebhookDeliveryJob(
            delivery_ref=f"DLV-{uuid.uuid4().hex[:10].upper()}",
            endpoint_id=ep.id,
            event_topic=str(event_topic or ep.event_topic).upper()[:48],
            payload_json=body_json,
            hmac_signature=sig,
            attempt_count=1,
            next_retry_seconds=backoff,
            status=status,
        )
        db.session.add(job)
        db.session.flush()
        db.session.add(WebhookAttemptTrace(
            trace_ref=f"TRC-{uuid.uuid4().hex[:10].upper()}",
            delivery_id=job.id,
            http_status=http_code,
            latency_ms=42,
        ))
        db.session.commit()
        return job.to_dict()

    @staticmethod
    def retry_or_dlq(delivery_id: int, admin_id: int, simulated_http_status: int = 200) -> dict:
        job = db.session.get(WebhookDeliveryJob, delivery_id)
        if not job:
            raise WebhookDispatchError("Webhook delivery job not found", 404)
        job.attempt_count += 1
        http_code = int(simulated_http_status)
        if 200 <= http_code < 300:
            job.status = 'DELIVERED'
            job.next_retry_seconds = 0
        elif job.attempt_count >= MAX_DELIVERY_ATTEMPTS:
            job.status = 'DEAD_LETTER'
            job.next_retry_seconds = 0
        else:
            job.status = 'RETRY_SCHEDULED'
            job.next_retry_seconds = compute_backoff_seconds(job.attempt_count)

        db.session.add(WebhookAttemptTrace(
            trace_ref=f"TRC-{uuid.uuid4().hex[:10].upper()}",
            delivery_id=job.id,
            http_status=http_code,
            latency_ms=38,
        ))
        audit = WebhookReplayAudit(
            replay_ref=f"RPL-{uuid.uuid4().hex[:10].upper()}",
            delivery_id=job.id,
            requested_by_admin_id=admin_id,
            outcome=job.status,
        )
        db.session.add(audit)
        db.session.commit()
        return {'delivery': job.to_dict(), 'replay': audit.to_dict()}
