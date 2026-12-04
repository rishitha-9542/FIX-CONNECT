"""
FIXCONNECT - Integrations Hub REST Blueprint (/api/integrations-hub)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required
from backend.utils.response import api_error, api_success
from backend.domains.integrations_hub.service import IntegrationsHubService
from backend.domains.integrations_hub.validators import IntegrationsHubError

integrations_hub_bp = Blueprint('integrations_hub', __name__, url_prefix='/api/integrations-hub')


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except IntegrationsHubError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@integrations_hub_bp.route('/clients', methods=['POST'])
@admin_required
@_handle_errors
def create_client():
    client = IntegrationsHubService.create_partner_client(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=client, message="Partner integration client created", status_code=201)


@integrations_hub_bp.route('/clients', methods=['GET'])
@admin_required
@_handle_errors
def list_clients():
    rows = IntegrationsHubService.list_clients()
    return api_success(data={'clients': rows, 'count': len(rows)})


@integrations_hub_bp.route('/clients/<int:client_id>/rotate-key', methods=['POST'])
@admin_required
@_handle_errors
def rotate_client_key(client_id: int):
    client = IntegrationsHubService.rotate_client_key(client_id)
    return api_success(data=client, message="Partner API key rotated")


@integrations_hub_bp.route('/clients/<int:client_id>/revoke', methods=['POST'])
@admin_required
@_handle_errors
def revoke_client(client_id: int):
    client = IntegrationsHubService.revoke_client(client_id)
    return api_success(data=client, message="Partner client revoked")


@integrations_hub_bp.route('/webhooks', methods=['POST'])
@admin_required
@_handle_errors
def register_webhook():
    wh = IntegrationsHubService.register_webhook(request.get_json(silent=True) or {})
    return api_success(data=wh, message="Webhook endpoint registered", status_code=201)


@integrations_hub_bp.route('/webhooks', methods=['GET'])
@admin_required
@_handle_errors
def list_webhooks():
    rows = IntegrationsHubService.list_webhooks()
    return api_success(data={'webhooks': rows, 'count': len(rows)})


@integrations_hub_bp.route('/webhooks/<int:endpoint_id>/dispatch', methods=['POST'])
@admin_required
@_handle_errors
def dispatch_webhook(endpoint_id: int):
    log = IntegrationsHubService.dispatch_webhook_event(endpoint_id, request.get_json(silent=True) or {})
    return api_success(data=log, message=f"Webhook dispatch status: {log['status']}", status_code=201)


@integrations_hub_bp.route('/deliveries', methods=['GET'])
@admin_required
@_handle_errors
def list_deliveries():
    rows = IntegrationsHubService.list_deliveries(status=request.args.get('status'))
    return api_success(data={'deliveries': rows, 'count': len(rows)})


@integrations_hub_bp.route('/deliveries/<int:delivery_id>/retry', methods=['POST'])
@admin_required
@_handle_errors
def retry_delivery(delivery_id: int):
    payload = request.get_json(silent=True) or {}
    log = IntegrationsHubService.retry_delivery(delivery_id, force_success=bool(payload.get('force_success', True)))
    return api_success(data=log, message=f"Delivery updated: {log['status']}")


@integrations_hub_bp.route('/erp-sync', methods=['POST'])
@admin_required
@_handle_errors
def create_erp_sync():
    job = IntegrationsHubService.create_erp_sync_job(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=job, message=f"ERP payload prepared ({job['payload_format']})", status_code=201)


@integrations_hub_bp.route('/erp-sync', methods=['GET'])
@admin_required
@_handle_errors
def list_erp_sync():
    rows = IntegrationsHubService.list_erp_jobs()
    return api_success(data={'erp_jobs': rows, 'count': len(rows)})


@integrations_hub_bp.route('/erp-sync/<int:job_id>/acknowledge', methods=['POST'])
@admin_required
@_handle_errors
def ack_erp_sync(job_id: int):
    payload = request.get_json(silent=True) or {}
    job = IntegrationsHubService.acknowledge_erp_job(job_id, external_doc_id=str(payload.get('external_doc_id') or ''))
    return api_success(data=job, message="ERP sync acknowledged")
