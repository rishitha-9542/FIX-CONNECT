"""
API integration & RBAC tests for BI Cohort Retention, Margin Waterfalls & Unit Economics (/api/bi-cohorts/*).
"""

import pytest

from backend.app import create_app
import backend.domains.bi_cohorts.models  # noqa: F401 - register ORM metadata before db.create_all()
from backend.domains.bi_cohorts.routes import bi_cohorts_bp
from backend.extensions import db
from backend.models import User


@pytest.fixture()
def bi_app():
    app = create_app('testing')
    if 'bi_cohorts' not in app.blueprints:
        app.register_blueprint(bi_cohorts_bp)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_users():
    cust = User(email='bi.cust@fixconnect.test', phone='9091000001', password_hash='x', role='CUSTOMER', status='ACTIVE')
    tech = User(email='bi.tech@fixconnect.test', phone='9091000002', password_hash='x', role='TECHNICIAN', status='ACTIVE')
    adm = User(email='bi.adm@fixconnect.test', phone='9091000003', password_hash='x', role='ADMIN', status='ACTIVE')
    db.session.add_all([cust, tech, adm])
    db.session.commit()
    return cust.id, tech.id, adm.id


def test_rbac_blocks_non_admin_and_unauthenticated(bi_app):
    with bi_app.app_context():
        cust_id, tech_id, adm_id = _seed_users()

    client = bi_app.test_client()

    assert client.get('/api/bi-cohorts/overview').status_code == 401
    assert client.get('/api/bi-cohorts/overview', headers={'X-User-Id': str(cust_id)}).status_code == 403
    assert client.get('/api/bi-cohorts/overview', headers={'X-User-Id': str(tech_id)}).status_code == 403
    assert client.post('/api/bi-cohorts/waterfalls', headers={'X-User-Id': str(tech_id)}, json={}).status_code == 403
    assert client.get('/api/bi-cohorts/export?dataset=cohorts', headers={'X-User-Id': str(cust_id)}).status_code == 403

    ok = client.get('/api/bi-cohorts/overview', headers={'X-User-Id': str(adm_id)})
    assert ok.status_code == 200
    assert ok.get_json()['data']['cohorts']['snapshot_count'] == 0


def test_cohort_snapshots_retention_curve_and_channel_summary(bi_app):
    with bi_app.app_context():
        _, _, adm_id = _seed_users()

    client = bi_app.test_client()
    headers = {'X-User-Id': str(adm_id)}

    # Create M0, M1, M3 for PAID_ADS (CAC = 1000.00/customer)
    m0 = client.post(
        '/api/bi-cohorts/cohorts/snapshots',
        headers=headers,
        json={
            'cohort_month': '2026-05',
            'acquisition_channel': 'PAID_ADS',
            'initial_customers': 100,
            'month_offset': 0,
            'retained_customers': 100,
            'cumulative_revenue_inr': 80000.00,
            'acquisition_spend_inr': 100000.00,
        },
    )
    assert m0.status_code == 201
    assert m0.get_json()['data']['snapshot']['health_grade'] == 'SUBOPTIMAL'

    # Duplicate rejected with 409
    dup = client.post(
        '/api/bi-cohorts/cohorts/snapshots',
        headers=headers,
        json={
            'cohort_month': '2026-05',
            'acquisition_channel': 'PAID_ADS',
            'initial_customers': 100,
            'month_offset': 0,
            'retained_customers': 100,
            'cumulative_revenue_inr': 85000.00,
            'acquisition_spend_inr': 100000.00,
        },
    )
    assert dup.status_code == 409

    # Upsert updates existing M0
    up = client.post(
        '/api/bi-cohorts/cohorts/snapshots?upsert=1',
        headers=headers,
        json={
            'cohort_month': '2026-05',
            'acquisition_channel': 'PAID_ADS',
            'initial_customers': 100,
            'month_offset': 0,
            'retained_customers': 100,
            'cumulative_revenue_inr': 85000.00,
            'acquisition_spend_inr': 100000.00,
        },
    )
    assert up.status_code == 200
    assert up.get_json()['data']['snapshot']['computed_ltv_inr'] == 850.0

    m1 = client.post(
        '/api/bi-cohorts/cohorts/snapshots',
        headers=headers,
        json={
            'cohort_month': '2026-05',
            'acquisition_channel': 'PAID_ADS',
            'initial_customers': 100,
            'month_offset': 1,
            'retained_customers': 78,
            'cumulative_revenue_inr': 180000.00,
            'acquisition_spend_inr': 100000.00,
        },
    )
    assert m1.status_code == 201
    assert m1.get_json()['data']['snapshot']['health_grade'] == 'HEALTHY'

    m3 = client.post(
        '/api/bi-cohorts/cohorts/snapshots',
        headers=headers,
        json={
            'cohort_month': '2026-05',
            'acquisition_channel': 'PAID_ADS',
            'initial_customers': 100,
            'month_offset': 3,
            'retained_customers': 62,
            'cumulative_revenue_inr': 340000.00,
            'acquisition_spend_inr': 100000.00,
        },
    )
    assert m3.status_code == 201
    m3_id = m3.get_json()['data']['snapshot']['id']
    assert m3.get_json()['data']['snapshot']['health_grade'] == 'SCALE_READY'

    # Also add REFERRAL snapshot
    ref = client.post(
        '/api/bi-cohorts/cohorts/snapshots',
        headers=headers,
        json={
            'cohort_month': '2026-05',
            'acquisition_channel': 'REFERRAL',
            'initial_customers': 50,
            'month_offset': 3,
            'retained_customers': 40,
            'cumulative_revenue_inr': 180000.00,
            'acquisition_spend_inr': 25000.00,
        },
    )
    assert ref.status_code == 201

    # Retention curve for PAID_ADS
    curve_resp = client.get(
        '/api/bi-cohorts/cohorts/retention-curve?cohort_month=2026-05&acquisition_channel=PAID_ADS',
        headers=headers,
    )
    assert curve_resp.status_code == 200
    curve = curve_resp.get_json()['data']['curve']
    assert curve['point_count'] == 3
    assert curve['payback_reached'] is True
    assert curve['payback_offset_month'] == 1
    assert curve['latest_ltv_cac_ratio'] == 3.4

    # Filter snapshots by health_grade
    filtered = client.get(
        '/api/bi-cohorts/cohorts/snapshots?health_grade=SCALE_READY',
        headers=headers,
    )
    assert filtered.status_code == 200
    assert filtered.get_json()['data']['count'] == 2

    # Channel LTV/CAC summary
    channels = client.get('/api/bi-cohorts/cohorts/channels?cohort_month=2026-05', headers=headers)
    assert channels.status_code == 200
    ch_rows = channels.get_json()['data']['channels']
    assert len(ch_rows) == 2

    # Delete snapshot and verify 404 on refetch
    del_resp = client.delete(f"/api/bi-cohorts/cohorts/snapshots/{m3_id}", headers=headers)
    assert del_resp.status_code == 200
    assert client.get(f"/api/bi-cohorts/cohorts/snapshots/{m3_id}", headers=headers).status_code == 404


def test_category_margin_waterfalls_and_portfolio_summary(bi_app):
    with bi_app.app_context():
        _, _, adm_id = _seed_users()

    client = bi_app.test_client()
    headers = {'X-User-Id': str(adm_id)}

    w1 = client.post(
        '/api/bi-cohorts/waterfalls',
        headers=headers,
        json={
            'period_month': '2026-05',
            'appliance_category': 'AC',
            'gross_billed_inr': 500000.00,
            'discounts_refunds_inr': 25000.00,
            'parts_cogs_inr': 135000.00,
            'tech_payout_inr': 160000.00,
            'warranty_reserve_inr': 19000.00,
            'gateway_fees_inr': 9500.00,
        },
    )
    assert w1.status_code == 201
    w1_data = w1.get_json()['data']
    assert w1_data['waterfall']['net_revenue_inr'] == 475000.0
    assert w1_data['waterfall']['contribution_margin_inr'] == 151500.0
    assert w1_data['waterfall']['contribution_margin_pct'] == 31.89
    assert len(w1_data['steps']) == 8

    # Duplicate rejected with 409
    assert client.post(
        '/api/bi-cohorts/waterfalls',
        headers=headers,
        json={
            'period_month': '2026-05',
            'appliance_category': 'AC',
            'gross_billed_inr': 100000.00,
        },
    ).status_code == 409

    # Second category
    w2 = client.post(
        '/api/bi-cohorts/waterfalls',
        headers=headers,
        json={
            'period_month': '2026-05',
            'appliance_category': 'RO_PURIFIER',
            'gross_billed_inr': 125000.00,
            'discounts_refunds_inr': 0.00,
            'parts_cogs_inr': 45000.00,
            'tech_payout_inr': 30000.00,
            'warranty_reserve_inr': 2500.00,
            'gateway_fees_inr': 2500.00,
        },
    )
    assert w2.status_code == 201

    listing = client.get('/api/bi-cohorts/waterfalls?period_month=2026-05', headers=headers)
    assert listing.status_code == 200
    ldata = listing.get_json()['data']
    assert ldata['count'] == 2
    assert ldata['portfolio_summary']['net_revenue_inr'] == 600000.0
    assert ldata['portfolio_summary']['contribution_margin_inr'] == 196500.0
    assert ldata['portfolio_summary']['contribution_margin_pct'] == 32.75


def test_technician_unit_economics_overview_and_csv_exports(bi_app):
    with bi_app.app_context():
        cust_id, tech_id, adm_id = _seed_users()

    client = bi_app.test_client()
    headers = {'X-User-Id': str(adm_id)}

    # Reject non-technician user id with 404
    bad_user = client.post(
        '/api/bi-cohorts/tech-economics',
        headers=headers,
        json={
            'technician_id': cust_id,
            'period_month': '2026-05',
            'jobs_completed': 20,
            'gross_revenue_inr': 40000.00,
        },
    )
    assert bad_user.status_code == 404

    ok = client.post(
        '/api/bi-cohorts/tech-economics',
        headers=headers,
        json={
            'technician_id': tech_id,
            'period_month': '2026-05',
            'jobs_completed': 40,
            'gross_revenue_inr': 80000.00,
            'incentive_payout_inr': 32000.00,
            'rework_cost_inr': 2000.00,
            'onboarding_cac_inr': 18000.00,
        },
    )
    assert ok.status_code == 201
    econ = ok.get_json()['data']['unit_economics']
    econ_id = econ['id']
    assert econ['net_margin_per_job_inr'] == 1150.0
    assert econ['payback_months'] == 0.39

    detail = client.get(f"/api/bi-cohorts/tech-economics/{econ_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.get_json()['data']['metrics']['payback_status'] == 'FAST_PAYBACK'

    # Overview & CSV export checks
    overview = client.get('/api/bi-cohorts/overview?period_month=2026-05', headers=headers)
    assert overview.status_code == 200
    ov = overview.get_json()['data']
    assert ov['tech_economics']['record_count'] == 1
    assert ov['tech_economics']['avg_net_margin_per_job_inr'] == 1150.0

    csv_resp = client.get('/api/bi-cohorts/export?dataset=cohorts', headers=headers)
    assert csv_resp.status_code == 200
    assert 'text/csv' in csv_resp.content_type
    assert b'snapshot_ref,cohort_month,acquisition_channel' in csv_resp.data

    bad_csv = client.get('/api/bi-cohorts/export?dataset=unknown', headers=headers)
    assert bad_csv.status_code == 400
