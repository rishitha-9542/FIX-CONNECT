"""
FIXCONNECT - Operations Intelligence & Analytics Routes (/api/analytics)
Exposes endpoints for platform heatmaps, technician cohort scoring, turnaround SLAs, and seasonal forecasting.
"""

from flask import Blueprint, request
from backend.services.analytics_service import AnalyticsService
from backend.utils.response import api_success
from backend.middleware.auth_middleware import admin_required

analytics_bp = Blueprint('analytics', __name__, url_prefix='/api/analytics')


@analytics_bp.route('/platform-kpis', methods=['GET'])
@admin_required
def get_platform_kpis():
    data = AnalyticsService.get_platform_master_kpis()
    return api_success(data=data)


@analytics_bp.route('/neighborhood-heatmap', methods=['GET'])
@admin_required
def get_neighborhood_heatmap():
    data = AnalyticsService.get_neighborhood_demand_heatmap()
    return api_success(data=data)


@analytics_bp.route('/turnaround-latency', methods=['GET'])
@admin_required
def get_turnaround_metrics():
    data = AnalyticsService.get_turnaround_latency_metrics()
    return api_success(data=data)


@analytics_bp.route('/technician-cohorts', methods=['GET'])
@admin_required
def get_cohort_scorecards():
    data = AnalyticsService.get_technician_cohort_scorecards()
    return api_success(data=data)


@analytics_bp.route('/seasonal-forecast', methods=['GET'])
@admin_required
def get_seasonal_forecast():
    month = request.args.get('month')
    data = AnalyticsService.get_seasonal_demand_forecast(month)
    return api_success(data=data)
