"""
API integration, RBAC & BOLA tests for Multi-Option Quote Negotiation & Revision Ledger (/api/quote-negotiation/*).
"""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import pytest

from backend.app import create_app
import backend.domains.quote_negotiation.models  # noqa: F401 - register ORM tables before db.create_all()
from backend.domains.quote_negotiation.models import QuotePackageBundle
from backend.domains.quote_negotiation.routes import quote_negotiation_bp
from backend.extensions import db
from backend.models import Booking, Customer, Technician, User


@pytest.fixture()
def qn_app():
    app = create_app('testing')
    if 'quote_negotiation' not in app.blueprints:
        app.register_blueprint(quote_negotiation_bp)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_entities():
    cust_u = User(email='qn.cust@fixconnect.test', phone='9191000001', password_hash='x', role='CUSTOMER', status='ACTIVE')
    other_cust_u = User(email='qn.cust2@fixconnect.test', phone='9191000002', password_hash='x', role='CUSTOMER', status='ACTIVE')
    tech_u = User(email='qn.tech@fixconnect.test', phone='9191000003', password_hash='x', role='TECHNICIAN', status='ACTIVE')
    other_tech_u = User(email='qn.tech2@fixconnect.test', phone='9191000004', password_hash='x', role='TECHNICIAN', status='ACTIVE')
    admin_u = User(email='qn.admin@fixconnect.test', phone='9191000005', password_hash='x', role='ADMIN', status='ACTIVE')
    db.session.add_all([cust_u, other_cust_u, tech_u, other_tech_u, admin_u])
    db.session.flush()

    cust = Customer(
        user_id=cust_u.id, name='Asha Rao', address='12 MG Road', area='Governorpet', pincode='520002'
    )
    other_cust = Customer(
        user_id=other_cust_u.id, name='Ravi Kumar', address='99 Benz Circle', area='Benz Circle', pincode='520010'
    )
    tech = Technician(user_id=tech_u.id, name='Suresh Tech', specialty='Refrigerator & AC')
    other_tech = Technician(user_id=other_tech_u.id, name='Vikram Tech', specialty='TV Repair')
    db.session.add_all([cust, other_cust, tech, other_tech])
    db.session.flush()

    b1 = Booking(
        id='BK-QN-1001',
        customer_id=cust.id,
        technician_id=tech.id,
        device_category='REFRIGERATOR',
        device_brand='LG',
        device_model='GL-T322',
        problem_description='Inverter PCB and relay assembly faulty',
        booking_date=date(2026, 12, 10),
        time_slot='MORNING',
        customer_address='12 MG Road',
        customer_area='Governorpet',
        customer_pincode='520002',
        customer_lat=Decimal('16.5062'),
        customer_lon=Decimal('80.6480'),
        booking_fee=Decimal('0.00'),
        status='INSPECTION_COMPLETED',
    )
    b2 = Booking(
        id='BK-QN-1002',
        customer_id=cust.id,
        technician_id=tech.id,
        device_category='AC',
        device_brand='Daikin',
        device_model='FTKF50',
        problem_description='Capacitor and fan motor replacement',
        booking_date=date(2026, 12, 11),
        time_slot='AFTERNOON',
        customer_address='12 MG Road',
        customer_area='Governorpet',
        customer_pincode='520002',
        customer_lat=Decimal('16.5062'),
        customer_lon=Decimal('80.6480'),
        booking_fee=Decimal('0.00'),
        status='INSPECTION_COMPLETED',
    )
    db.session.add_all([b1, b2])
    db.session.commit()

    return {
        'cust_u': cust_u.id,
        'other_cust_u': other_cust_u.id,
        'tech_u': tech_u.id,
        'other_tech_u': other_tech_u.id,
        'admin_u': admin_u.id,
    }


def test_rbac_and_bola_protections(qn_app):
    with qn_app.app_context():
        ids = _seed_entities()

    client = qn_app.test_client()

    # Unauthenticated blocked
    assert client.get('/api/quote-negotiation/bundles').status_code == 401
    assert client.post('/api/quote-negotiation/bundles', json={}).status_code == 401

    # Customer & unrelated technician cannot create bundle
    payload = {
        'booking_id': 'BK-QN-1001',
        'diagnosis_summary': 'Inverter PCB and compressor overload relay defective',
        'parts_count': 2,
        'oem_base_parts_cost_inr': 4000.00,
        'labor_cost_inr': 600.00,
    }
    assert client.post(
        '/api/quote-negotiation/bundles',
        headers={'X-User-Id': str(ids['cust_u'])},
        json=payload,
    ).status_code == 403
    assert client.post(
        '/api/quote-negotiation/bundles',
        headers={'X-User-Id': str(ids['other_tech_u'])},
        json=payload,
    ).status_code == 403

    # Assigned technician creates bundle
    created = client.post(
        '/api/quote-negotiation/bundles',
        headers={'X-User-Id': str(ids['tech_u'])},
        json=payload,
    )
    assert created.status_code == 201
    bundle_id = created.get_json()['data']['id']

    # Unrelated customer cannot view or lock bundle (BOLA 403)
    assert client.get(
        f'/api/quote-negotiation/bundles/{bundle_id}',
        headers={'X-User-Id': str(ids['other_cust_u'])},
    ).status_code == 403
    assert client.post(
        f'/api/quote-negotiation/bundles/{bundle_id}/lock',
        headers={'X-User-Id': str(ids['other_cust_u'])},
        json={'tier_code': 'OEM'},
    ).status_code == 403

    # Non-admin blocked from margin leakage analytics
    assert client.get(
        '/api/quote-negotiation/analytics/margin-leakage',
        headers={'X-User-Id': str(ids['cust_u'])},
    ).status_code == 403
    assert client.get(
        '/api/quote-negotiation/analytics/margin-leakage',
        headers={'X-User-Id': str(ids['tech_u'])},
    ).status_code == 403


def test_full_negotiation_counter_offer_lock_and_analytics_flow(qn_app):
    with qn_app.app_context():
        ids = _seed_entities()

    client = qn_app.test_client()
    tech_h = {'X-User-Id': str(ids['tech_u'])}
    cust_h = {'X-User-Id': str(ids['cust_u'])}
    admin_h = {'X-User-Id': str(ids['admin_u'])}

    # 1. Technician creates 3-tier bundle (OEM, CERTIFIED_AFTERMARKET, ECO_REFURBISHED)
    create_res = client.post(
        '/api/quote-negotiation/bundles',
        headers=tech_h,
        json={
            'booking_id': 'BK-QN-1001',
            'diagnosis_summary': 'Main PCB + relay kit replacement required',
            'parts_count': 2,  # 5% bundle discount
            'oem_base_parts_cost_inr': 4000.00,
            'labor_cost_inr': 600.00,
        },
    )
    assert create_res.status_code == 201
    bundle = create_res.get_json()['data']
    bundle_id = bundle['id']
    assert bundle['booking_fee_inr'] == 0.0
    assert bundle['inspection_fee_inr'] == 199.0
    assert bundle['gst_rate_pct'] == 18.0
    assert len(bundle['tiers']) == 3

    # Customer view must hide COGS/margin internals
    cust_view = client.get(f'/api/quote-negotiation/bundles/by-booking/BK-QN-1001', headers=cust_h)
    assert cust_view.status_code == 200
    assert 'wholesale_cogs_inr' not in cust_view.get_json()['data']['tiers'][0]

    # 2. Side-by-side comparison
    comp = client.get(f'/api/quote-negotiation/bundles/{bundle_id}/compare', headers=cust_h)
    assert comp.status_code == 200
    comp_data = comp.get_json()['data']
    assert comp_data['tier_count'] == 3
    aftermarket_tier = next(t for t in bundle['tiers'] if t['tier_code'] == 'CERTIFIED_AFTERMARKET')

    # 3. Preview & submit counter-offer (blocked when breaching margin floor, allowed when within guardrail)
    blocked = client.post(
        f"/api/quote-negotiation/bundles/{bundle_id}/tiers/{aftermarket_tier['id']}/counter-offer",
        headers=cust_h,
        json={'requested_discount_pct': 35.0},
    )
    assert blocked.status_code == 422

    preview = client.post(
        f"/api/quote-negotiation/bundles/{bundle_id}/tiers/{aftermarket_tier['id']}/counter-offer/preview",
        headers=cust_h,
        json={'requested_discount_pct': 8.0},
    )
    assert preview.status_code == 200
    assert preview.get_json()['data']['is_feasible'] is True

    offer_res = client.post(
        f"/api/quote-negotiation/bundles/{bundle_id}/tiers/{aftermarket_tier['id']}/counter-offer",
        headers=cust_h,
        json={'requested_discount_pct': 8.0, 'note': 'Approve immediately at 8% off'},
    )
    assert offer_res.status_code == 201
    offer_id = offer_res.get_json()['data']['id']

    # 4. Technician accepts counter-offer
    accept_res = client.post(
        f'/api/quote-negotiation/counter-offers/{offer_id}/respond',
        headers=tech_h,
        json={'action': 'ACCEPT', 'note': 'Accepted for loyal customer'},
    )
    assert accept_res.status_code == 200
    assert accept_res.get_json()['data']['offer']['status'] == 'ACCEPTED'

    # 5. Customer locks Certified Aftermarket tier
    lock_res = client.post(
        f'/api/quote-negotiation/bundles/{bundle_id}/lock',
        headers=cust_h,
        json={'tier_id': aftermarket_tier['id'], 'notes': 'Locked after negotiation'},
    )
    assert lock_res.status_code == 200
    lock_data = lock_res.get_json()['data']
    assert lock_data['bundle']['status'] == 'LOCKED'
    assert lock_data['locked_tier']['tier_code'] == 'CERTIFIED_AFTERMARKET'
    assert len(lock_data['lock_revision']['lock_hash']) == 64

    # 6. Revision timeline shows BUNDLE_CREATED -> COUNTER_SUBMITTED -> COUNTER_ACCEPTED -> TIER_LOCKED
    rev_res = client.get(f'/api/quote-negotiation/bundles/{bundle_id}/revisions', headers=cust_h)
    assert rev_res.status_code == 200
    events = [r['event_type'] for r in rev_res.get_json()['data']['revisions']]
    assert events == ['BUNDLE_CREATED', 'COUNTER_SUBMITTED', 'COUNTER_ACCEPTED', 'TIER_LOCKED']

    # 7. Admin margin leakage analytics
    analytics = client.get('/api/quote-negotiation/analytics/margin-leakage', headers=admin_h)
    assert analytics.status_code == 200
    a_data = analytics.get_json()['data']
    assert a_data['locked_bundles'] == 1
    assert a_data['tier_conversion']['CERTIFIED_AFTERMARKET']['locked_count'] == 1
    assert a_data['financial_summary']['total_locked_gst_18pct_inr'] > 0
    assert a_data['financial_summary']['total_counter_discount_leakage_inr'] > 0


def test_deferral_199_protection_and_expiry_guard(qn_app):
    with qn_app.app_context():
        ids = _seed_entities()

    client = qn_app.test_client()
    tech_h = {'X-User-Id': str(ids['tech_u'])}
    cust_h = {'X-User-Id': str(ids['cust_u'])}

    # Create bundle for BK-QN-1002
    res = client.post(
        '/api/quote-negotiation/bundles',
        headers=tech_h,
        json={
            'booking_id': 'BK-QN-1002',
            'diagnosis_summary': 'Fan motor and start capacitor worn out',
            'parts_count': 2,
            'oem_base_parts_cost_inr': 3200.00,
            'labor_cost_inr': 500.00,
        },
    )
    assert res.status_code == 201
    bundle_id = res.get_json()['data']['id']

    # Attempt to waive INR 199 fee on defer -> blocked (422)
    waive_try = client.post(
        f'/api/quote-negotiation/bundles/{bundle_id}/defer',
        headers=cust_h,
        json={'decision': 'DEFER', 'waive_inspection_fee': True},
    )
    assert waive_try.status_code == 422

    # Valid defer protects strictly INR 199.00
    defer_ok = client.post(
        f'/api/quote-negotiation/bundles/{bundle_id}/defer',
        headers=cust_h,
        json={'decision': 'DEFER', 'inspection_fee_inr': 199.00, 'reason': 'Will repair next month'},
    )
    assert defer_ok.status_code == 200
    d_data = defer_ok.get_json()['data']
    assert d_data['bundle']['status'] == 'DEFERRED_INSPECTION_ONLY'
    assert d_data['bundle']['final_payable_inr'] == 199.0
    assert d_data['deferral_protection']['final_payable_inr'] == 199.0

    # Verify expired bundle blocks counter-offers
    with qn_app.app_context():
        b = db.session.get(QuotePackageBundle, bundle_id)
        b.status = 'OPEN'
        b.expires_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=1)
        db.session.commit()
        tier_id = b.tiers.first().id

    expired_co = client.post(
        f'/api/quote-negotiation/bundles/{bundle_id}/tiers/{tier_id}/counter-offer',
        headers=cust_h,
        json={'requested_discount_pct': 5.0},
    )
    assert expired_co.status_code == 409
