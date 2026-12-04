"""
FIXCONNECT - Operations Intelligence & Analytics Routes (/api/analytics)
Exposes endpoints for platform heatmaps, technician cohort scoring,
turnaround SLAs, seasonal forecasting, SLA watchdog, fraud review, and CSV exports.
"""

from flask import Blueprint, Response, request, g
from backend.services.analytics_service import AnalyticsService
from backend.services.sla_monitor_service import SlaMonitorService
from backend.services.fraud_prevention_service import FraudPreventionService
from backend.utils.response import api_success, api_error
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


@analytics_bp.route('/sla-monitor', methods=['GET'])
@admin_required
def get_sla_monitor_feed():
    only_breaches = request.args.get('only_breaches', '0') == '1'
    data = SlaMonitorService.list_incidents(only_breaches=only_breaches)
    return api_success(data=data)


@analytics_bp.route('/sla-monitor/delays', methods=['POST'])
@admin_required
def record_sla_delay():
    data = request.get_json() or {}
    booking_id = data.get('booking_id')
    if not booking_id:
        return api_error("booking_id is required", status_code=400)

    delay_minutes = int(data.get('delay_minutes', 0))
    technician_id = int(data.get('technician_id', 1))
    customer_id = int(data.get('customer_id', 1))
    reason = data.get('reason', 'Operational dispatch delay')

    record = SlaMonitorService.record_delay(
        booking_id=booking_id,
        technician_id=technician_id,
        customer_id=customer_id,
        delay_minutes=delay_minutes,
        reason=reason,
    )
    return api_success(data=record, message="SLA arrival delay recorded", status_code=201)


@analytics_bp.route('/sla-monitor/<incident_id>/resolve', methods=['POST'])
@admin_required
def resolve_sla_incident(incident_id):
    ok, result = SlaMonitorService.resolve_incident(incident_id)
    if not ok:
        return api_error(message=result, status_code=404)
    return api_success(data=result, message="SLA incident marked as resolved")


@analytics_bp.route('/fraud-incidents', methods=['GET'])
@admin_required
def get_fraud_incidents():
    items = FraudPreventionService.list_recent_incidents()
    return api_success(data={'incidents': items, 'total': len(items)})


@analytics_bp.route('/fraud-incidents/evaluate', methods=['POST'])
@admin_required
def evaluate_fraud_rule():
    data = request.get_json() or {}
    rule = (data.get('rule') or '').strip().upper()
    if rule == 'DURATION':
        result = FraudPreventionService.verify_job_duration(
            booking_id=data.get('booking_id', ''),
            technician_id=int(data.get('technician_id', 1)),
            arrival_time_iso=data.get('arrival_time_iso', ''),
            completion_time_iso=data.get('completion_time_iso', ''),
            has_otp_verified=bool(data.get('has_otp_verified', False)),
        )
        return api_success(data=result)
    if rule == 'PART_MARKUP':
        result = FraudPreventionService.verify_part_pricing_guardrail(
            part_sku=data.get('part_sku', 'PART-001'),
            catalog_base_price=float(data.get('catalog_base_price', 100.0)),
            quoted_price=float(data.get('quoted_price', 100.0)),
            booking_id=data.get('booking_id', ''),
            technician_id=int(data.get('technician_id', 1)),
        )
        return api_success(data=result)
    return api_error("Unsupported fraud rule. Use DURATION or PART_MARKUP.", status_code=400)


@analytics_bp.route('/fraud-incidents/<incident_id>/review', methods=['POST'])
@admin_required
def review_fraud_incident(incident_id):
    data = request.get_json() or {}
    review_status = data.get('review_status', 'CLEARED')
    ok, result = FraudPreventionService.review_incident(incident_id, review_status, g.current_user.id)
    if not ok:
        return api_error(message=result, status_code=400)
    return api_success(data=result, message="Fraud incident review updated")


@analytics_bp.route('/reports/export', methods=['GET'])
@admin_required
def export_analytics_report():
    fmt = (request.args.get('format') or 'json').strip().lower()
    report_type = request.args.get('type', 'overview')
    if fmt == 'csv':
        csv_body = AnalyticsService.export_report_csv()
        return Response(
            csv_body,
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename="fixconnect_operations_report.csv"'},
        )
    return api_success(data=AnalyticsService.export_operational_report(report_type))
