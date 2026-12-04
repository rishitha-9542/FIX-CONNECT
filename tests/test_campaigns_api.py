"""
API integration, lifecycle, budget/usage exhaustion, RBAC, and IDOR tests
for Referral & Promotional Campaigns (/api/campaigns/*).
"""

from datetime import datetime, timedelta, timezone
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
from backend.services.customer_loyalty_rewards_service import CustomerLoyaltyRewardsService
import backend.domains.referral_campaigns.models  # noqa: F401
from backend.domains.referral_campaigns.routes import referral_campaigns_bp


@pytest.fixture()
def campaigns_app():
    app = create_app('testing')
    if referral_campaigns_bp.name not in app.blueprints:
        app.register_blueprint(referral_campaigns_bp)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_users():
    cust1 = User(email='cmp.cust1@fixconnect.test', phone='9090000001', password_hash='x', role='CUSTOMER', status='ACTIVE')
    cust2 = User(email='cmp.cust2@fixconnect.test', phone='9090000002', password_hash='x', role='CUSTOMER', status='ACTIVE')
    tech = User(email='cmp.tech@fixconnect.test', phone='9090000003', password_hash='x', role='TECHNICIAN', status='ACTIVE')
    admin = User(email='cmp.admin@fixconnect.test', phone='9090000004', password_hash='x', role='ADMIN', status='ACTIVE')
    db.session.add_all([cust1, cust2, tech, admin])
    db.session.commit()
    return cust1.id, cust2.id, tech.id, admin.id


def test_sync_defaults_from_loyalty_and_idempotency(campaigns_app):
    with campaigns_app.app_context():
        cust1_id, _c2, _t, adm_id = _seed_users()

    client = campaigns_app.test_client()

    # First sync seeds all CustomerLoyaltyRewardsService.ACTIVE_COUPONS entries
    resp1 = client.post('/api/campaigns/campaigns/sync-defaults', headers={'X-User-Id': str(adm_id)})
    assert resp1.status_code == 200
    data1 = resp1.get_json()['data']
    assert data1['source_coupon_count'] == len(CustomerLoyaltyRewardsService.ACTIVE_COUPONS)
    assert len(data1['created_campaign_codes']) == len(CustomerLoyaltyRewardsService.ACTIVE_COUPONS)

    # Second sync is idempotent (no new campaigns created)
    resp2 = client.post('/api/campaigns/campaigns/sync-defaults', headers={'X-User-Id': str(adm_id)})
    assert resp2.status_code == 200
    data2 = resp2.get_json()['data']
    assert data2['created_campaign_codes'] == []
    assert data2['count'] == len(CustomerLoyaltyRewardsService.ACTIVE_COUPONS)

    # Validate COOLSUMMER10 for customer
    val_resp = client.post(
        '/api/campaigns/validate',
        headers={'X-User-Id': str(cust1_id)},
        json={'coupon_code': 'COOLSUMMER10', 'order_amount_inr': '1500.00'},
    )
    assert val_resp.status_code == 200
    val_data = val_resp.get_json()['data']
    assert val_data['eligible'] is True
    assert val_data['discount_inr'] == 150.0
    assert val_data['net_payable_inr'] == 1350.0


def test_campaign_lifecycle_budget_exhaustion_and_caps(campaigns_app):
    with campaigns_app.app_context():
        cust1_id, cust2_id, _t, adm_id = _seed_users()

    client = campaigns_app.test_client()
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    # Create a geo/category restricted campaign in DRAFT with tight budget (250) and 2 global uses
    create_resp = client.post(
        '/api/campaigns/campaigns',
        headers={'X-User-Id': str(adm_id)},
        json={
            'campaign_code': 'VJA_WINTER_150',
            'name': 'Vijayawada AC Winter Saver',
            'channel': 'GEO_TARGETED',
            'discount_type': 'FLAT_INR',
            'discount_value': '150.00',
            'min_order_inr': '600.00',
            'allowed_cities': ['Vijayawada'],
            'allowed_categories': ['Air Conditioner'],
            'total_budget_inr': '250.00',
            'max_global_uses': 5,
            'max_uses_per_customer': 1,
            'valid_from': (now - timedelta(hours=1)).isoformat(),
            'valid_to': (now + timedelta(days=7)).isoformat(),
            'status': 'DRAFT',
            'coupon_codes': ['VJAWIN150'],
        },
    )
    assert create_resp.status_code == 201
    cmp_id = create_resp.get_json()['data']['id']

    # While DRAFT, validate returns eligible=False
    draft_val = client.post(
        '/api/campaigns/validate',
        headers={'X-User-Id': str(cust1_id)},
        json={
            'coupon_code': 'VJAWIN150',
            'order_amount_inr': '900.00',
            'city': 'Vijayawada',
            'appliance_category': 'Air Conditioner',
        },
    )
    assert draft_val.status_code == 200
    assert draft_val.get_json()['data']['eligible'] is False
    assert draft_val.get_json()['data']['reason_code'] == 'CAMPAIGN_NOT_ACTIVE'

    # Activate campaign
    act_resp = client.patch(
        f'/api/campaigns/campaigns/{cmp_id}/status',
        headers={'X-User-Id': str(adm_id)},
        json={'status': 'ACTIVE'},
    )
    assert act_resp.status_code == 200
    assert act_resp.get_json()['data']['status'] == 'ACTIVE'

    # City mismatch rejected on redeem
    bad_city = client.post(
        '/api/campaigns/redeem',
        headers={'X-User-Id': str(cust1_id)},
        json={
            'coupon_code': 'VJAWIN150',
            'order_amount_inr': '900.00',
            'city': 'Visakhapatnam',
            'appliance_category': 'Air Conditioner',
            'booking_id': 5001,
        },
    )
    assert bad_city.status_code == 400

    # Customer 1 redeems 150.00 (remaining budget = 100.00)
    red1 = client.post(
        '/api/campaigns/redeem',
        headers={'X-User-Id': str(cust1_id)},
        json={
            'coupon_code': 'VJAWIN150',
            'order_amount_inr': '900.00',
            'city': 'Vijayawada',
            'appliance_category': 'Air Conditioner',
            'booking_id': 5001,
        },
    )
    assert red1.status_code == 201
    red1_data = red1.get_json()['data']
    assert red1_data['quote']['discount_inr'] == 150.0
    assert red1_data['campaign']['status'] == 'ACTIVE'
    assert red1_data['campaign']['remaining_budget_inr'] == 100.0

    # Customer 1 cannot redeem a second time (max_uses_per_customer=1)
    red1_dup_cust = client.post(
        '/api/campaigns/redeem',
        headers={'X-User-Id': str(cust1_id)},
        json={
            'coupon_code': 'VJAWIN150',
            'order_amount_inr': '900.00',
            'city': 'Vijayawada',
            'appliance_category': 'Air Conditioner',
            'booking_id': 5002,
        },
    )
    assert red1_dup_cust.status_code == 409

    # Customer 2 cannot reuse booking_id=5001
    dup_booking = client.post(
        '/api/campaigns/redeem',
        headers={'X-User-Id': str(cust2_id)},
        json={
            'coupon_code': 'VJAWIN150',
            'order_amount_inr': '900.00',
            'city': 'Vijayawada',
            'appliance_category': 'Air Conditioner',
            'booking_id': 5001,
        },
    )
    assert dup_booking.status_code == 409

    # Customer 2 redeems -> remaining budget was 100.00, so discount caps at 100.00 and auto-exhausts campaign!
    red2 = client.post(
        '/api/campaigns/redeem',
        headers={'X-User-Id': str(cust2_id)},
        json={
            'coupon_code': 'VJAWIN150',
            'order_amount_inr': '900.00',
            'city': 'Vijayawada',
            'appliance_category': 'Air Conditioner',
            'booking_id': 5003,
        },
    )
    assert red2.status_code == 201
    red2_data = red2.get_json()['data']
    assert red2_data['quote']['discount_inr'] == 100.0
    assert red2_data['quote']['budget_capped'] is True
    assert red2_data['quote']['auto_exhausted'] is True
    assert red2_data['campaign']['status'] == 'EXHAUSTED'
    assert red2_data['campaign']['consumed_budget_inr'] == 250.0

    # Cannot reactivate an exhausted campaign without budget top-up
    reactivate = client.patch(
        f'/api/campaigns/campaigns/{cmp_id}/status',
        headers={'X-User-Id': str(adm_id)},
        json={'status': 'ACTIVE'},
    )
    assert reactivate.status_code == 409

    # Analytics & CSV export reflect both redemptions
    analytics_resp = client.get('/api/campaigns/analytics', headers={'X-User-Id': str(adm_id)})
    assert analytics_resp.status_code == 200
    an = analytics_resp.get_json()['data']
    assert an['total_redemptions'] == 2
    assert an['total_discount_inr'] == 250.0
    assert an['gross_order_value_inr'] == 1800.0
    assert an['exhausted_campaigns'] == 1

    csv_resp = client.get('/api/campaigns/analytics.csv', headers={'X-User-Id': str(adm_id)})
    assert csv_resp.status_code == 200
    assert 'text/csv' in csv_resp.content_type
    assert 'VJAWIN150' in csv_resp.get_data(as_text=True)


def test_global_usage_cap_auto_exhaustion(campaigns_app):
    with campaigns_app.app_context():
        cust1_id, cust2_id, _t, adm_id = _seed_users()

    client = campaigns_app.test_client()
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    create_resp = client.post(
        '/api/campaigns/campaigns',
        headers={'X-User-Id': str(adm_id)},
        json={
            'campaign_code': 'LIMITED_2_USES',
            'name': 'Flash 2 Uses Campaign',
            'channel': 'APP_EXCLUSIVE',
            'discount_type': 'FLAT_INR',
            'discount_value': '100.00',
            'min_order_inr': '300.00',
            'total_budget_inr': '5000.00',
            'max_global_uses': 2,
            'max_uses_per_customer': 1,
            'valid_from': (now - timedelta(hours=1)).isoformat(),
            'valid_to': (now + timedelta(days=1)).isoformat(),
            'status': 'ACTIVE',
            'coupon_codes': ['FLASH2'],
        },
    )
    assert create_resp.status_code == 201

    r1 = client.post(
        '/api/campaigns/redeem',
        headers={'X-User-Id': str(cust1_id)},
        json={'coupon_code': 'FLASH2', 'order_amount_inr': '500.00'},
    )
    assert r1.status_code == 201
    assert r1.get_json()['data']['campaign']['status'] == 'ACTIVE'

    r2 = client.post(
        '/api/campaigns/redeem',
        headers={'X-User-Id': str(cust2_id)},
        json={'coupon_code': 'FLASH2', 'order_amount_inr': '500.00'},
    )
    assert r2.status_code == 201
    assert r2.get_json()['data']['campaign']['status'] == 'EXHAUSTED'
    assert r2.get_json()['data']['campaign']['current_global_uses'] == 2


def test_rbac_and_idor_enforcement(campaigns_app):
    with campaigns_app.app_context():
        cust1_id, cust2_id, tech_id, adm_id = _seed_users()

    client = campaigns_app.test_client()

    # Unauthenticated -> 401
    assert client.get('/api/campaigns/campaigns').status_code == 401
    assert client.post('/api/campaigns/validate', json={'coupon_code': 'FIXVJA100', 'order_amount_inr': 500}).status_code == 401

    # Sync defaults as admin so coupons exist
    assert client.post('/api/campaigns/campaigns/sync-defaults', headers={'X-User-Id': str(adm_id)}).status_code == 200

    # Customer and technician forbidden from admin endpoints
    for uid in (cust1_id, tech_id):
        assert client.get('/api/campaigns/campaigns', headers={'X-User-Id': str(uid)}).status_code == 403
        assert client.post('/api/campaigns/campaigns/sync-defaults', headers={'X-User-Id': str(uid)}).status_code == 403
        assert client.get('/api/campaigns/analytics', headers={'X-User-Id': str(uid)}).status_code == 403

    # Technician forbidden from customer validate/redeem endpoints
    assert client.post(
        '/api/campaigns/validate',
        headers={'X-User-Id': str(tech_id)},
        json={'coupon_code': 'FIXVJA100', 'order_amount_inr': '700.00'},
    ).status_code == 403

    # Customer cannot validate/redeem or query redemptions on behalf of another customer (IDOR)
    assert client.post(
        '/api/campaigns/validate',
        headers={'X-User-Id': str(cust1_id)},
        json={'coupon_code': 'FIXVJA100', 'order_amount_inr': '700.00', 'customer_id': cust2_id},
    ).status_code == 403
    assert client.post(
        '/api/campaigns/redeem',
        headers={'X-User-Id': str(cust1_id)},
        json={'coupon_code': 'FIXVJA100', 'order_amount_inr': '700.00', 'customer_id': cust2_id},
    ).status_code == 403
    assert client.get(
        f'/api/campaigns/redemptions?customer_id={cust2_id}',
        headers={'X-User-Id': str(cust1_id)},
    ).status_code == 403

    # Customer can inspect their own redemptions
    own_redeem = client.post(
        '/api/campaigns/redeem',
        headers={'X-User-Id': str(cust1_id)},
        json={'coupon_code': 'FIXVJA100', 'order_amount_inr': '700.00'},
    )
    assert own_redeem.status_code == 201
    own_list = client.get('/api/campaigns/redemptions', headers={'X-User-Id': str(cust1_id)})
    assert own_list.status_code == 200
    assert own_list.get_json()['data']['count'] == 1
