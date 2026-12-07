"""
FIXCONNECT - Technician Rewards REST Blueprint (/api/technician-rewards)
"""

from functools import wraps
from flask import Blueprint, request

from backend.domains.technician_rewards.service import TechnicianRewardsService
from backend.domains.technician_rewards.validators import TechnicianRewardsError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

technician_rewards_bp = Blueprint(
    'technician_rewards',
    __name__,
    url_prefix='/api/technician-rewards',
)


def _handle_trw_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except TechnicianRewardsError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@technician_rewards_bp.route('/overview', methods=['GET'])
@login_required
@_handle_trw_errors
def get_overview():
    return api_success(data=TechnicianRewardsService.get_overview())


@technician_rewards_bp.route('/tiers', methods=['POST'])
@admin_required
@_handle_trw_errors
def create_tier():
    payload = request.get_json(silent=True) or {}
    res = TechnicianRewardsService.create_tier(payload)
    return api_success(data=res, message=f"Tier {res['tier_code']} created", status_code=201)


@technician_rewards_bp.route('/evaluate', methods=['POST'])
@login_required
@_handle_trw_errors
def evaluate_milestone():
    payload = request.get_json(silent=True) or {}
    res = TechnicianRewardsService.evaluate_monthly_milestone(
        technician_id=int(payload.get('technician_id', 0)),
        month_tag=payload.get('month_tag', '2026-12'),
        completed_jobs=int(payload.get('completed_jobs', 0)),
        avg_rating=float(payload.get('avg_rating', 0.0)),
        rework_rate_pct=float(payload.get('rework_rate_pct', 0.0)),
        streak_days=int(payload.get('streak_days', 0)),
    )
    return api_success(data=res, message="Monthly milestone evaluated", status_code=201)


@technician_rewards_bp.route('/payouts/<int:payout_id>/approve', methods=['POST'])
@admin_required
@_handle_trw_errors
def approve_bonus(payout_id):
    res = TechnicianRewardsService.approve_bonus(payout_id)
    return api_success(data=res, message="Milestone bonus approved")
