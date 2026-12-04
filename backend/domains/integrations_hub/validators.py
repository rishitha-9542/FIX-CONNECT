"""
FIXCONNECT - Integrations Hub Input Validators & URL SSRF Safety Guards
"""

from decimal import Decimal, InvalidOperation
import ipaddress
from typing import Any, Dict, List
from urllib.parse import urlparse

from backend.domains.integrations_hub.models import (
    ERP_DIRECTIONS,
    ERP_TARGETS,
    PARTNER_TYPES,
    WEBHOOK_EVENT_TYPES,
)


class IntegrationsHubError(Exception):
    """Typed domain validation / security error."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


ALLOWED_SCOPES = {
    'bookings:read',
    'bookings:write',
    'invoices:read',
    'warranty:read',
    'warranty:write',
    'webhooks:manage',
    'erp:sync',
}

BLOCKED_HOSTNAMES = {'localhost', '127.0.0.1', '0.0.0.0', '::1', 'metadata.google.internal'}


def validate_safe_webhook_url(url: str) -> str:
    cleaned = str(url or '').strip()
    parsed = urlparse(cleaned)
    if parsed.scheme != 'https':
        raise IntegrationsHubError("Webhook target_url must use https://")
    host = (parsed.hostname or '').strip().lower()
    if not host or host in BLOCKED_HOSTNAMES or host.endswith('.local'):
        raise IntegrationsHubError("Webhook target_url points to a restricted host")

    try:
        ip_obj = ipaddress.ip_address(host)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
            raise IntegrationsHubError("Webhook target_url cannot target private or link-local IP space")
    except ValueError:
        pass
    return cleaned[:255]


def validate_partner_client_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    partner_name = str(data.get('partner_name') or '').strip()
    if len(partner_name) < 2:
        raise IntegrationsHubError("partner_name is required")
    partner_type = str(data.get('partner_type') or '').strip().upper()
    if partner_type not in PARTNER_TYPES:
        raise IntegrationsHubError(f"partner_type must be one of {PARTNER_TYPES}")

    raw_scopes = data.get('scopes') or ['bookings:read']
    if not isinstance(raw_scopes, list) or not raw_scopes:
        raise IntegrationsHubError("scopes must be a non-empty list")
    scopes: List[str] = []
    for s in raw_scopes:
        sc = str(s).strip()
        if sc not in ALLOWED_SCOPES:
            raise IntegrationsHubError(f"Unsupported scope '{sc}'")
        if sc not in scopes:
            scopes.append(sc)

    rate_limit = int(data.get('rate_limit_per_min') or 120)
    if rate_limit < 10 or rate_limit > 10000:
        raise IntegrationsHubError("rate_limit_per_min must be between 10 and 10000")

    return {
        'partner_name': partner_name[:120],
        'partner_type': partner_type,
        'scopes': scopes,
        'rate_limit_per_min': rate_limit,
    }


def validate_webhook_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    client_id = int(data.get('client_id') or 0)
    if client_id <= 0:
        raise IntegrationsHubError("client_id is required")
    target_url = validate_safe_webhook_url(str(data.get('target_url') or ''))

    raw_events = data.get('subscribed_events') or ['INVOICE_ISSUED']
    if not isinstance(raw_events, list) or not raw_events:
        raise IntegrationsHubError("subscribed_events must be a non-empty list")
    events: List[str] = []
    for ev in raw_events:
        code = str(ev).strip().upper()
        if code not in WEBHOOK_EVENT_TYPES:
            raise IntegrationsHubError(f"Unsupported webhook event '{code}'")
        if code not in events:
            events.append(code)

    max_retries = int(data.get('max_retries') or 5)
    if max_retries < 1 or max_retries > 10:
        raise IntegrationsHubError("max_retries must be between 1 and 10")

    return {
        'client_id': client_id,
        'target_url': target_url,
        'subscribed_events': events,
        'max_retries': max_retries,
    }


def validate_erp_sync_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    erp_target = str(data.get('erp_target') or 'TALLY_PRIME').strip().upper()
    if erp_target not in ERP_TARGETS:
        raise IntegrationsHubError(f"erp_target must be one of {ERP_TARGETS}")
    direction = str(data.get('sync_direction') or 'OUTBOUND_INVOICE').strip().upper()
    if direction not in ERP_DIRECTIONS:
        raise IntegrationsHubError(f"sync_direction must be one of {ERP_DIRECTIONS}")

    entity_type = str(data.get('entity_type') or 'INVOICE').strip().upper()
    entity_id = str(data.get('entity_id') or '').strip()
    party_name = str(data.get('party_name') or 'Walk-in Customer').strip()
    voucher_date = str(data.get('voucher_date') or '').strip()
    if not entity_id:
        raise IntegrationsHubError("entity_id is required")

    try:
        taxable = Decimal(str(data.get('taxable_amount') or '0')).quantize(Decimal('0.01'))
        cgst = Decimal(str(data.get('cgst_amount') or '0')).quantize(Decimal('0.01'))
        sgst = Decimal(str(data.get('sgst_amount') or '0')).quantize(Decimal('0.01'))
        igst = Decimal(str(data.get('igst_amount') or '0')).quantize(Decimal('0.01'))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise IntegrationsHubError("Invalid decimal amount in ERP sync payload") from exc

    if taxable <= Decimal('0.00'):
        raise IntegrationsHubError("taxable_amount must be > 0")

    return {
        'erp_target': erp_target,
        'sync_direction': direction,
        'entity_type': entity_type[:40],
        'entity_id': entity_id[:64],
        'party_name': party_name[:120],
        'voucher_date': voucher_date or '20261204',
        'taxable_amount': taxable,
        'cgst_amount': cgst,
        'sgst_amount': sgst,
        'igst_amount': igst,
    }
