"""
API integration & RBAC tests for Warranty Claims Hub, Free Revisit Dispatch &
Reserve Arbitration (/api/warranty-hub/*).
"""

from datetime import datetime, timedelta, timezone
import pytest

from backend.app import create_app
import backend.domains.warranty_claims_hub.models  # noqa: F401 - register ORM metadata
from backend.domains.warranty_claims_hub.routes import warranty_claims_hub_bp
from backend.extensions import db
from backend.models import User


@pytest.fixture()
def wc_app():
    app = create_app('testing')
    if 'warranty_claims_hub' not in app.blueprints:
        app.register_blueprint(warranty_claims_hub_bp)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_users():
    cust = User(email='wc.cust@fixconnect.test', phone='9092000001', password_hash='x', role='CUSTOMER', status='ACTIVE')
    tech1 = User(email='wc.tech1@fixconnect.test', phone='9092000002', password_hash='x', role='TECHNICIAN', status='ACTIVE')
    tech2 = User(email='wc.tech2@fixconnect.test', phone='9092000003', password_hash='x', role='TECHNICIAN', status='ACTIVE')
    adm = User(email='wc.adm@fixconnect.test', phone='9092000004', password_hash='x', role='ADMIN', status='ACTIVE')
    db.session.add_all([cust, tech1, tech2, adm])
    db.session.commit()
    return cust.id, tech1.id, tech2.id, adm.id


def test_rbac_enforcement_across_warranty_hub(wc_app):
    with wc_app.app_context():
        cust_id, tech1_id, _, adm_id = _seed_users()

    client = wc_app.test_client()

    assert client.get('/api/warranty-hub/analytics/overview').status_code == 401
    assert client.get('/api/warranty-hub/analytics/overview', headers={'X-User-Id': str(cust_id)}).status_code == 403
    assert client.get('/api/warranty-hub/analytics/overview', headers={'X-User-Id': str(tech1_id)}).status_code == 403
    assert client.post('/api/warranty-hub/reserve-pools', headers={'X-User-Id': str(tech1_id)}, json={}).status_code == 403
    assert client.get('/api/warranty-hub/chargebacks', headers={'X-User-Id': str(cust_id)}).status_code == 403
    assert client.post('/api/warranty-hub/revisits', headers={'X-User-Id': str(tech1_id)}, json={}).status_code == 403

    ok = client.get('/api/warranty-hub/analytics/overview', headers={'X-User-Id': str(adm_id)})
    assert ok.status_code == 200
    assert ok.get_json()['data']['reserve_summary']['pool_count'] == 0


def test_reserve_pool_ledger_topup_drawdown_and_adequacy(wc_app):
    with wc_app.app_context():
        _, _, _, adm_id = _seed_users()

    client = wc_app.test_client()
    adm_headers = {'X-User-Id': str(adm_id)}
    month_str = datetime.now(timezone.utc).strftime('%Y-%m')

    created = client.post(
        '/api/warranty-hub/reserve-pools',
        headers=adm_headers,
        json={
            'period_month': month_str,
            'appliance_category': 'AC',
            'opening_balance_inr': 20000.00,
            'minimum_solvency_floor_inr': 15000.00,
            'note': 'AC warranty pool seed',
        },
    )
    assert created.status_code == 201
    pool_id = created.get_json()['data']['pool']['id']
    assert created.get_json()['data']['pool']['solvency_status'] == 'SOLVENT'

    # Duplicate without upsert -> 409
    dup = client.post(
        '/api/warranty-hub/reserve-pools',
        headers=adm_headers,
        json={
            'period_month': month_str,
            'appliance_category': 'AC',
            'opening_balance_inr': 25000.00,
        },
    )
    assert dup.status_code == 409

    # Top up +5000 -> 25000
    topup = client.post(
        f'/api/warranty-hub/reserve-pools/{pool_id}/top-up',
        headers=adm_headers,
        json={'amount_inr': 5000.00, 'note': 'Monthly replenishment'},
    )
    assert topup.status_code == 200
    assert topup.get_json()['data']['pool']['current_balance_inr'] == 25000.0

    # Drawdown 8000 -> 17000 (WATCH because 17000 / 15000 = 1.1333 < 1.25)
    draw = client.post(
        f'/api/warranty-hub/reserve-pools/{pool_id}/drawdown',
        headers=adm_headers,
        json={'amount_inr': 8000.00, 'note': 'Q4 settlement'},
    )
    assert draw.status_code == 200
    assert draw.get_json()['data']['pool']['current_balance_inr'] == 17000.0
    assert draw.get_json()['data']['pool']['solvency_status'] == 'WATCH'

    # Overdraft blocked
    over = client.post(
        f'/api/warranty-hub/reserve-pools/{pool_id}/drawdown',
        headers=adm_headers,
        json={'amount_inr': 50000.00},
    )
    assert over.status_code == 400

    adeq = client.get(f'/api/warranty-hub/reserve-pools/{pool_id}/adequacy', headers=adm_headers)
    assert adeq.status_code == 200
    assert adeq.get_json()['data']['adequacy']['solvency_status'] == 'WATCH'


def test_revisit_dispatch_clustering_chargeback_appeal_and_adjudication_flow(wc_app):
    with wc_app.app_context():
        cust_id, tech1_id, tech2_id, adm_id = _seed_users()

    client = wc_app.test_client()
    adm_headers = {'X-User-Id': str(adm_id)}
    cust_headers = {'X-User-Id': str(cust_id)}
    tech1_headers = {'X-User-Id': str(tech1_id)}
    tech2_headers = {'X-User-Id': str(tech2_id)}

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    month_str = now.strftime('%Y-%m')

    # Seed reserve pool
    pool_res = client.post(
        '/api/warranty-hub/reserve-pools',
        headers=adm_headers,
        json={
            'period_month': month_str,
            'appliance_category': 'AC',
            'opening_balance_inr': 30000.00,
            'minimum_solvency_floor_inr': 10000.00,
        },
    )
    pool_id = pool_res.get_json()['data']['pool']['id']

    # Reject revisit with non-zero inspection fee
    bad_fee = client.post(
        '/api/warranty-hub/revisits',
        headers=cust_headers,
        json={
            'original_booking_id': 'BK-9001',
            'original_technician_id': tech1_id,
            'appliance_category': 'AC',
            'symptom': 'AC not cooling after gas refill',
            'repair_completed_at': (now - timedelta(days=5)).isoformat(),
            'inspection_fee_inr': 199.00,
        },
    )
    assert bad_fee.status_code == 400

    # Reject revisit outside 30-day warranty window
    expired = client.post(
        '/api/warranty-hub/revisits',
        headers=cust_headers,
        json={
            'original_booking_id': 'BK-9002',
            'original_technician_id': tech1_id,
            'appliance_category': 'AC',
            'symptom': 'AC not cooling after gas refill',
            'repair_completed_at': (now - timedelta(days=34)).isoformat(),
        },
    )
    assert expired.status_code == 400

    # Customer schedules valid INR 0.00 revisit within 30 days
    rev1 = client.post(
        '/api/warranty-hub/revisits',
        headers=cust_headers,
        json={
            'original_booking_id': 'BK-9003',
            'original_technician_id': tech1_id,
            'appliance_category': 'AC',
            'symptom': 'AC not cooling after refrigerant refill',
            'repair_completed_at': (now - timedelta(days=5)).isoformat(),
            'claim_filed_at': now.isoformat(),
            'estimated_revisit_cost_inr': 1000.00,
            'fault_party': 'TECHNICIAN_WORKMANSHIP',
            'reserve_pool_id': pool_id,
        },
    )
    assert rev1.status_code == 201
    rev1_data = rev1.get_json()['data']
    dispatch_id = rev1_data['dispatch']['id']
    cb_id = rev1_data['chargeback']['id']
    assert rev1_data['dispatch']['inspection_fee_inr'] == 0.0
    assert rev1_data['dispatch']['labor_fee_inr'] == 0.0
    # Day 5 workmanship -> 60% tech chargeback = 600.00, 40% reserve = 400.00
    assert rev1_data['chargeback']['chargeback_amount_inr'] == 600.0
    assert rev1_data['arbitration']['reserve_drawdown_inr'] == 400.0

    # Second similar claim links into same cluster!
    rev2 = client.post(
        '/api/warranty-hub/revisits',
        headers=adm_headers,
        json={
            'original_booking_id': 'BK-9004',
            'customer_id': cust_id,
            'original_technician_id': tech1_id,
            'appliance_category': 'AC',
            'symptom': 'Split AC warm air no chilling after gas service',
            'repair_completed_at': (now - timedelta(days=3)).isoformat(),
            'claim_filed_at': now.isoformat(),
            'estimated_revisit_cost_inr': 500.00,
            'fault_party': 'OEM_SPARE_PART',
        },
    )
    assert rev2.status_code == 201
    assert rev2.get_json()['data']['cluster']['id'] == rev1_data['cluster']['id']
    assert rev2.get_json()['data']['cluster']['claim_count'] == 2
    assert rev2.get_json()['data']['chargeback'] is None  # OEM fault -> 0 tech chargeback

    # Other technician cannot appeal tech1's chargeback
    forbidden_appeal = client.post(
        f'/api/warranty-hub/chargebacks/{cb_id}/appeal',
        headers=tech2_headers,
        json={'appeal_reason': 'Not my job, trying to appeal anyway'},
    )
    assert forbidden_appeal.status_code == 403

    # Tech1 appeals own chargeback
    appeal = client.post(
        f'/api/warranty-hub/chargebacks/{cb_id}/appeal',
        headers=tech1_headers,
        json={'appeal_reason': 'Customer condenser fan motor had pre-existing fault.'},
    )
    assert appeal.status_code == 200
    assert appeal.get_json()['data']['chargeback']['status'] == 'APPEALED'

    # Admin adjudicates PARTIAL_ADJUSTED to 250.00 (shifts 350.00 difference to reserve committed)
    adj = client.post(
        f'/api/warranty-hub/chargebacks/{cb_id}/adjudicate',
        headers=adm_headers,
        json={
            'decision': 'PARTIAL_ADJUSTED',
            'adjusted_amount_inr': 250.00,
            'adjudication_notes': 'Verified partial condenser wear.',
        },
    )
    assert adj.status_code == 200
    assert adj.get_json()['data']['chargeback']['adjudicated_amount_inr'] == 250.0

    # Complete revisit dispatch -> commits drawdown on reserve pool
    comp = client.post(
        f'/api/warranty-hub/revisits/{dispatch_id}/transition',
        headers=tech1_headers,
        json={'dispatch_status': 'COMPLETED', 'resolution_notes': 'Re-brazed flare nut and vacuum tested.'},
    )
    assert comp.status_code == 200
    assert comp.get_json()['data']['dispatch']['dispatch_status'] == 'COMPLETED'

    # Overview & CSV export
    overview = client.get('/api/warranty-hub/analytics/overview', headers=adm_headers)
    assert overview.status_code == 200
    ov_data = overview.get_json()['data']
    assert ov_data['revisit_summary']['total_revisits'] == 2
    assert ov_data['revisit_summary']['zero_fee_invariant_verified'] is True

    csv_resp = client.get('/api/warranty-hub/analytics/export.csv', headers=adm_headers)
    assert csv_resp.status_code == 200
    assert 'text/csv' in csv_resp.content_type
    assert 'BK-9003' in csv_resp.get_data(as_text=True)
