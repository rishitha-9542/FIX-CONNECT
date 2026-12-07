"""
FIXCONNECT - API Webhook Dispatch REST Blueprint (/api/webhook-dispatch)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.api_webhook_dispatch.service import ApiWebhookDispatchService
from backend.domains.api_webhook_dispatch.validators import WebhookDispatchError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

api_webhook_dispatch_bp = Blueprint(
    'api_webhook_dispatch',
    __name__,
    url_prefix='/api/webhook-dispatch',
)


def _handle_whk_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except WebhookDispatchError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@api_webhook_dispatch_bp.route('/overview', methods=['GET'])
@admin_required
@_handle_whk_errors
def get_overview():
    return api_success(data=ApiWebhookDispatchService.get_overview())


@api_webhook_dispatch_bp.route('/endpoints', methods=['POST'])
@admin_required
@_handle_whk_errors
def register_endpoint():
    payload = request.get_json(silent=True) or {}
    res = ApiWebhookDispatchService.register_endpoint(
        partner_name=payload.get('partner_name', ''),
        target_url=payload.get('target_url', ''),
        event_topic=payload.get('event_topic', ''),
        signing_secret=payload.get('signing_secret'),
    )
    return api_success(data=res, message=f"Endpoint {res['endpoint_ref']} registered", status_code=201)


@api_webhook_dispatch_bp.route('/dispatch', methods=['POST'])
@login_required
@_handle_whk_errors
def dispatch_event():
    payload = request.get_json(silent=True) or {}
    res = ApiWebhookDispatchService.dispatch_event(
        endpoint_id=int(payload.get('endpoint_id', 0)),
        event_topic=payload.get('event_topic', ''),
        payload=payload.get('payload') or {},
        simulated_http_status=int(payload.get('simulated_http_status', 200)),
    )
    return api_success(data=res, message="Webhook event dispatched", status_code=201)


@api_webhook_dispatch_bp.route('/deliveries/<int:delivery_id>/replay', methods=['POST'])
@admin_required
@_handle_whk_errors
def replay_delivery(delivery_id):
    payload = request.get_json(silent=True) or {}
    admin_id = int(getattr(g, 'user_id', None) or 8)
    res = ApiWebhookDispatchService.retry_or_dlq(
        delivery_id=delivery_id,
        admin_id=admin_id,
        simulated_http_status=int(payload.get('simulated_http_status', 200)),
    )
    return api_success(data=res, message="Webhook delivery replayed", status_code=201)
