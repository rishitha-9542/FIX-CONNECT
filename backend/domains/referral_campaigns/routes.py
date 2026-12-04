"""
FIXCONNECT - Referral & Promotional Campaigns REST Blueprint (/api/campaigns)
"""

from functools import wraps
from flask import Blueprint, Response, g, request

from backend.middleware.auth_middleware import admin_required, roles_required
from backend.utils.response import api_error, api_success
from backend.domains.referral_campaigns.service import ReferralCampaignService
from backend.domains.referral_campaigns.validators import CampaignError

referral_campaigns_bp = Blueprint(
    'referral_campaigns',
    __name__,
    url_prefix='/api/campaigns',
)


def _handle_campaign_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except CampaignError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@referral_campaigns_bp.route('/campaigns/sync-defaults', methods=['POST'])
@admin_required
@_handle_campaign_errors
def sync_default_campaigns():
    result = ReferralCampaignService.sync_default_campaigns(actor_user_id=g.current_user.id)
    return api_success(
        data=result,
        message=f"Synchronized {result['source_coupon_count']} canonical loyalty coupon campaign(s)",
    )


@referral_campaigns_bp.route('/campaigns', methods=['POST'])
@admin_required
@_handle_campaign_errors
def create_campaign():
    created = ReferralCampaignService.create_campaign(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(
        data=created,
        message=f"Campaign {created['campaign_code']} created",
        status_code=201,
    )


@referral_campaigns_bp.route('/campaigns', methods=['GET'])
@admin_required
@_handle_campaign_errors
def list_campaigns():
    rows = ReferralCampaignService.list_campaigns(
        channel=request.args.get('channel'),
        status=request.args.get('status'),
        search=request.args.get('search'),
    )
    return api_success(data={'campaigns': rows, 'count': len(rows)})


@referral_campaigns_bp.route('/campaigns/<int:campaign_id>', methods=['GET'])
@admin_required
@_handle_campaign_errors
def get_campaign(campaign_id: int):
    detail = ReferralCampaignService.get_campaign(campaign_id)
    return api_success(data=detail)


@referral_campaigns_bp.route('/campaigns/<int:campaign_id>/coupons', methods=['POST'])
@admin_required
@_handle_campaign_errors
def add_coupon_code(campaign_id: int):
    coupon = ReferralCampaignService.add_coupon_code(
        campaign_id=campaign_id,
        payload=request.get_json(silent=True) or {},
    )
    return api_success(
        data=coupon,
        message=f"Coupon code {coupon['coupon_code']} attached",
        status_code=201,
    )


@referral_campaigns_bp.route('/campaigns/<int:campaign_id>/status', methods=['PATCH', 'POST'])
@admin_required
@_handle_campaign_errors
def update_campaign_status(campaign_id: int):
    updated = ReferralCampaignService.update_campaign_status(
        campaign_id=campaign_id,
        payload=request.get_json(silent=True) or {},
    )
    return api_success(
        data=updated,
        message=f"Campaign {updated['campaign_code']} status changed to {updated['status']}",
    )


@referral_campaigns_bp.route('/analytics', methods=['GET'])
@admin_required
@_handle_campaign_errors
def campaign_analytics():
    report = ReferralCampaignService.get_analytics(channel=request.args.get('channel'))
    return api_success(data=report)


@referral_campaigns_bp.route('/analytics.csv', methods=['GET'])
@admin_required
@_handle_campaign_errors
def export_analytics_csv():
    csv_text = ReferralCampaignService.export_redemptions_csv(
        campaign_id=request.args.get('campaign_id', type=int),
    )
    return Response(
        csv_text,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename="campaign_redemptions.csv"'},
    )


@referral_campaigns_bp.route('/validate', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_campaign_errors
def validate_coupon_quote():
    quote = ReferralCampaignService.validate_quote(
        payload=request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
        actor_role=g.current_user.role,
    )
    return api_success(data=quote, message=quote['message'])


@referral_campaigns_bp.route('/redeem', methods=['POST'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_campaign_errors
def redeem_coupon():
    result = ReferralCampaignService.redeem_coupon(
        payload=request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
        actor_role=g.current_user.role,
    )
    return api_success(
        data=result,
        message=f"Coupon redeemed ({result['redemption']['redemption_ref']})",
        status_code=201,
    )


@referral_campaigns_bp.route('/redemptions', methods=['GET'])
@roles_required('CUSTOMER', 'ADMIN')
@_handle_campaign_errors
def list_redemptions():
    rows = ReferralCampaignService.list_redemptions(
        actor_user_id=g.current_user.id,
        actor_role=g.current_user.role,
        campaign_id=request.args.get('campaign_id', type=int),
        customer_id=request.args.get('customer_id', type=int),
    )
    return api_success(data={'redemptions': rows, 'count': len(rows)})
