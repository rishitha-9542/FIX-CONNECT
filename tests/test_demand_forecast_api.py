"""
API integration & RBAC tests for Spare Parts Demand Forecasting & Auto-Replenishment (/api/demand-forecasting/*).
"""

import pytest

from backend.app import create_app
import backend.domains.demand_forecasting.models  # noqa: F401 - register ORM metadata before db.create_all()
from backend.domains.demand_forecasting.routes import demand_forecasting_bp
from backend.extensions import db
from backend.models import User


@pytest.fixture()
def forecast_app():
    app = create_app('testing')
    if 'demand_forecasting' not in app.blueprints:
        app.register_blueprint(demand_forecasting_bp)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_users():
    cust = User(email='df.cust@fixconnect.test', phone='9090000001', password_hash='x', role='CUSTOMER', status='ACTIVE')
    tech = User(email='df.tech@fixconnect.test', phone='9090000002', password_hash='x', role='TECHNICIAN', status='ACTIVE')
    adm = User(email='df.adm@fixconnect.test', phone='9090000003', password_hash='x', role='ADMIN', status='ACTIVE')
    db.session.add_all([cust, tech, adm])
    db.session.commit()
    return cust.id, tech.id, adm.id


def test_rbac_blocks_non_admin_and_unauthenticated(forecast_app):
    with forecast_app.app_context():
        cust_id, tech_id, adm_id = _seed_users()

    client = forecast_app.test_client()

    assert client.get('/api/demand-forecasting/profiles').status_code == 401
    assert client.get('/api/demand-forecasting/profiles', headers={'X-User-Id': str(cust_id)}).status_code == 403
    assert client.get('/api/demand-forecasting/profiles', headers={'X-User-Id': str(tech_id)}).status_code == 403
    assert client.post('/api/demand-forecasting/replenishment/scan', headers={'X-User-Id': str(tech_id)}).status_code == 403

    ok = client.get('/api/demand-forecasting/profiles', headers={'X-User-Id': str(adm_id)})
    assert ok.status_code == 200
    assert ok.get_json()['data']['count'] == 0


def test_profile_lifecycle_eoq_seasonal_forecast_and_matrix_pareto(forecast_app):
    with forecast_app.app_context():
        _, _, adm_id = _seed_users()

    client = forecast_app.test_client()
    headers = {'X-User-Id': str(adm_id)}

    # 1. Create high-value AC compressor profile (steady demand -> X)
    p1 = client.post(
        '/api/demand-forecasting/profiles',
        headers=headers,
        json={
            'sku': 'COMP-DAIKIN-15T',
            'part_name': 'Daikin 1.5T Inverter Rotary Compressor',
            'seasonal_category': 'AC_COOLING_COMPONENTS',
            'warehouse_code': 'VJA-HUB-01',
            'avg_daily_demand': 4.0,
            'demand_std_dev': 0.8,
            'lead_time_days': 7.0,
            'lead_time_std_dev': 1.0,
            'unit_cost': 4500.00,
            'ordering_cost': 800.00,
            'holding_rate_pct': 20.00,
            'current_on_hand': 12,
            'service_level': 0.99,
        },
    )
    assert p1.status_code == 201
    p1_data = p1.get_json()['data']
    prof1 = p1_data['profile']
    assert prof1['abc_xyz_class'] == 'AX'
    assert prof1['safety_stock_units'] > 0
    assert prof1['reorder_point_units'] > prof1['safety_stock_units']
    assert prof1['eoq_units'] > 0
    assert prof1['below_rop'] is True
    assert p1_data['metrics']['z_score_multiplier'] == 2.326

    # Duplicate SKU rejected with 409
    dup = client.post(
        '/api/demand-forecasting/profiles',
        headers=headers,
        json={
            'sku': 'COMP-DAIKIN-15T',
            'part_name': 'Duplicate',
            'seasonal_category': 'AC_COOLING_COMPONENTS',
            'avg_daily_demand': 2.0,
            'lead_time_days': 5.0,
            'unit_cost': 1000.00,
        },
    )
    assert dup.status_code == 409

    # 2. Create lower-value erratic washing machine part
    p2 = client.post(
        '/api/demand-forecasting/profiles',
        headers=headers,
        json={
            'sku': 'PUMP-IFB-30W',
            'part_name': 'IFB Magnetic Drain Pump 30W',
            'seasonal_category': 'WASHING_MACHINE_COMPONENTS',
            'warehouse_code': 'VJA-HUB-01',
            'avg_daily_demand': 1.0,
            'demand_std_dev': 0.7,
            'lead_time_days': 4.0,
            'unit_cost': 400.00,
            'ordering_cost': 200.00,
            'holding_rate_pct': 20.00,
            'current_on_hand': 50,
        },
    )
    assert p2.status_code == 201
    prof2 = p2.get_json()['data']['profile']
    assert prof2['xyz_class'] == 'Z'
    assert prof2['below_rop'] is False

    # 3. Run 12-month seasonal forecast on AC profile
    fc_resp = client.post(
        f"/api/demand-forecasting/profiles/{prof1['id']}/forecast",
        headers=headers,
        json={'horizon_months': 12},
    )
    assert fc_resp.status_code == 201
    fc_data = fc_resp.get_json()['data']
    assert len(fc_data['months']) == 12
    assert 5 in fc_data['peak_surge_months']

    fc_list = client.get(
        f"/api/demand-forecasting/profiles/{prof1['id']}/forecasts",
        headers=headers,
    )
    assert fc_list.status_code == 200
    assert fc_list.get_json()['data']['count'] == 12

    # 4. Update stock delta & check validation
    bad_stock = client.patch(
        f"/api/demand-forecasting/profiles/{prof1['id']}/stock",
        headers=headers,
        json={'delta': -99},
    )
    assert bad_stock.status_code == 400

    adj = client.patch(
        f"/api/demand-forecasting/profiles/{prof1['id']}/stock",
        headers=headers,
        json={'delta': -6},
    )
    assert adj.status_code == 200
    assert adj.get_json()['data']['profile']['current_on_hand'] == 6

    # 5. Matrix summary & Pareto reclassification
    mat = client.get('/api/demand-forecasting/matrix', headers=headers)
    assert mat.status_code == 200
    assert mat.get_json()['data']['total_active_skus'] == 2
    assert len(mat.get_json()['data']['matrix']) == 9

    reclass = client.post('/api/demand-forecasting/matrix/reclassify', headers=headers)
    assert reclass.status_code == 200
    assert reclass.get_json()['data']['total_profiles'] == 2


def test_replenishment_scan_idempotency_and_proposal_review_flow(forecast_app):
    with forecast_app.app_context():
        _, _, adm_id = _seed_users()

    client = forecast_app.test_client()
    headers = {'X-User-Id': str(adm_id)}

    # Profile A: critical stockout risk (on_hand = 2 <= safety_stock)
    r1 = client.post(
        '/api/demand-forecasting/profiles',
        headers=headers,
        json={
            'sku': 'NTC-PROBE-10K',
            'part_name': 'NTC Thermistor Probe 10K',
            'seasonal_category': 'REFRIGERATOR_COMPONENTS',
            'avg_daily_demand': 5.0,
            'demand_std_dev': 1.5,
            'lead_time_days': 6.0,
            'unit_cost': 350.00,
            'current_on_hand': 2,
        },
    )
    assert r1.status_code == 201

    # Profile B: reorder now (on_hand above safety stock but <= ROP)
    r2 = client.post(
        '/api/demand-forecasting/profiles',
        headers=headers,
        json={
            'sku': 'CAP-RUN-45UF',
            'part_name': 'Dual Run Motor Capacitor 45+5 uF',
            'seasonal_category': 'AC_COOLING_COMPONENTS',
            'avg_daily_demand': 4.0,
            'demand_std_dev': 1.0,
            'lead_time_days': 5.0,
            'unit_cost': 220.00,
            'current_on_hand': 22,
        },
    )
    assert r2.status_code == 201
    p2 = r2.get_json()['data']['profile']
    assert p2['safety_stock_units'] < 22 <= p2['reorder_point_units']

    # First scan creates 2 proposals
    scan1 = client.post('/api/demand-forecasting/replenishment/scan', headers=headers, json={})
    assert scan1.status_code == 201
    s1_data = scan1.get_json()['data']
    assert s1_data['created_count'] == 2

    # Second scan is idempotent (skips existing pending proposals)
    scan2 = client.post('/api/demand-forecasting/replenishment/scan', headers=headers, json={})
    assert scan2.status_code == 200
    s2_data = scan2.get_json()['data']
    assert s2_data['created_count'] == 0
    assert s2_data['skipped_existing_count'] == 2

    # List proposals -> critical comes first
    listed = client.get('/api/demand-forecasting/proposals', headers=headers)
    assert listed.status_code == 200
    proposals = listed.get_json()['data']['proposals']
    assert len(proposals) == 2
    assert proposals[0]['urgency'] == 'CRITICAL_STOCKOUT_RISK'
    assert proposals[1]['urgency'] == 'REORDER_NOW'

    # Approve first proposal
    approve = client.post(
        f"/api/demand-forecasting/proposals/{proposals[0]['id']}/review",
        headers=headers,
        json={'status': 'APPROVED_FOR_PO'},
    )
    assert approve.status_code == 200
    app_data = approve.get_json()['data']
    assert app_data['status'] == 'APPROVED_FOR_PO'
    assert app_data['approved_by_user_id'] == adm_id
    assert app_data['reviewed_at'] is not None

    # Re-reviewing an already approved proposal returns 409
    re_review = client.post(
        f"/api/demand-forecasting/proposals/{proposals[0]['id']}/review",
        headers=headers,
        json={'status': 'DISMISSED'},
    )
    assert re_review.status_code == 409

    # Dismiss second proposal
    dismiss = client.post(
        f"/api/demand-forecasting/proposals/{proposals[1]['id']}/review",
        headers=headers,
        json={'status': 'DISMISSED'},
    )
    assert dismiss.status_code == 200
    assert dismiss.get_json()['data']['status'] == 'DISMISSED'
