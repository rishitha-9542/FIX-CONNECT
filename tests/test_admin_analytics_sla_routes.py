"""
Integration tests for persistent SLA watchdog incidents, fraud anomaly rules,
live operational KPI analytics, and formula-safe CSV exports.
"""

from backend.extensions import db
from backend.models import SLAMonitorIncident, FraudWatchdogIncident


def test_sla_watchdog_and_fraud_incident_persistence_routes(client, admin_headers, customer_headers, app):
    # 1. Customer denied access to admin SLA/fraud endpoints
    assert client.get('/api/analytics/sla-monitor', headers=customer_headers).status_code == 403
    assert client.get('/api/analytics/fraud-incidents', headers=customer_headers).status_code == 403

    # 2. Admin records >15m delay -> persisted SLAMonitorIncident with penalty & voucher
    r_delay = client.post(
        '/api/analytics/sla-monitor/delays',
        headers=admin_headers,
        json={
            'booking_id': 'BK-1001',
            'technician_id': 1,
            'customer_id': 1,
            'delay_minutes': 28,
            'reason': 'Heavy arterial congestion near Benz Circle',
        },
    )
    assert r_delay.status_code == 201
    inc = r_delay.get_json()['data']
    assert inc['is_sla_breach'] is True
    assert inc['customer_voucher_issued'] == 50.0
    incident_id = inc['incident_id']

    # 3. SLA feed lists persisted incident & Admin resolves it
    r_feed = client.get('/api/analytics/sla-monitor?only_breaches=1', headers=admin_headers)
    assert r_feed.status_code == 200
    feed = r_feed.get_json()['data']
    assert feed['summary']['breach_count'] >= 1
    assert any(row['incident_id'] == incident_id for row in feed['incidents'])

    r_res = client.post(
        f'/api/analytics/sla-monitor/{incident_id}/resolve',
        headers=admin_headers,
        json={},
    )
    assert r_res.status_code == 200
    assert r_res.get_json()['data']['status'] == 'RESOLVED'

    # 4. Evaluate Fraud rule -> persists FraudWatchdogIncident & Admin reviews it
    r_fraud = client.post(
        '/api/analytics/fraud-incidents/evaluate',
        headers=admin_headers,
        json={
            'rule': 'PART_MARKUP',
            'part_sku': 'COMP-CAP-45MF',
            'catalog_base_price': 500.0,
            'quoted_price': 1200.0,
            'booking_id': 'BK-1001',
            'technician_id': 1,
        },
    )
    assert r_fraud.status_code == 200
    assert r_fraud.get_json()['data']['is_approved'] is False

    r_flist = client.get('/api/analytics/fraud-incidents', headers=admin_headers)
    assert r_flist.status_code == 200
    fraud_rows = r_flist.get_json()['data']['incidents']
    assert len(fraud_rows) >= 1
    fid = fraud_rows[0]['incident_id']

    r_review = client.post(
        f'/api/analytics/fraud-incidents/{fid}/review',
        headers=admin_headers,
        json={'review_status': 'CONFIRMED_BLOCK'},
    )
    assert r_review.status_code == 200
    assert r_review.get_json()['data']['review_status'] == 'CONFIRMED_BLOCK'

    with app.app_context():
        assert db.session.get(SLAMonitorIncident, incident_id).status == 'RESOLVED'
        assert db.session.get(FraudWatchdogIncident, fid).review_status == 'CONFIRMED_BLOCK'


def test_live_analytics_kpis_and_csv_export(client, admin_headers):
    r_kpi = client.get('/api/analytics/platform-kpis', headers=admin_headers)
    assert r_kpi.status_code == 200
    kpis = r_kpi.get_json()['data']
    assert kpis['total_registered_customers'] >= 1
    assert kpis['zero_fee_booking_compliance'] == 100.0

    r_json = client.get('/api/analytics/reports/export', headers=admin_headers)
    assert r_json.status_code == 200
    assert 'platform_kpis' in r_json.get_json()['data']

    r_csv = client.get('/api/analytics/reports/export?format=csv', headers=admin_headers)
    assert r_csv.status_code == 200
    assert 'text/csv' in r_csv.content_type
    assert b'PLATFORM_KPI' in r_csv.data
