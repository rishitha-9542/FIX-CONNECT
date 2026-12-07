"""
API integration, municipal zone, delegate ceiling, booking prefill,
and strict RBAC/IDOR security tests for customer_prefs (/api/customer-prefs/*).
"""

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
import backend.domains.customer_prefs.models  # noqa: F401
from backend.domains.customer_prefs.routes import customer_prefs_bp


@pytest.fixture()
def prefs_app():
    app = create_app('testing')
    if 'customer_prefs' not in app.blueprints:
        app.register_blueprint(customer_prefs_bp)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_users():
    c1 = User(email='cp.c1@fixconnect.test', phone='9110000001', password_hash='x', role='CUSTOMER', status='ACTIVE')
    c2 = User(email='cp.c2@fixconnect.test', phone='9110000002', password_hash='x', role='CUSTOMER', status='ACTIVE')
    t1 = User(email='cp.t1@fixconnect.test', phone='9110000003', password_hash='x', role='TECHNICIAN', status='ACTIVE')
    a1 = User(email='cp.a1@fixconnect.test', phone='9110000004', password_hash='x', role='ADMIN', status='ACTIVE')
    db.session.add_all([c1, c2, t1, a1])
    db.session.commit()
    return c1.id, c2.id, t1.id, a1.id


def test_saved_address_lifecycle_zone_and_default_switching(prefs_app):
    with prefs_app.app_context():
        c1_id, _c2_id, _t1_id, _a1_id = _seed_users()

    client = prefs_app.test_client()
    h1 = {'X-User-Id': str(c1_id)}

    # Zone preview endpoint
    z1 = client.get('/api/customer-prefs/zone-check?pincode=520010', headers=h1)
    assert z1.status_code == 200
    assert z1.get_json()['data']['municipal_zone'] == 'VIJAYAWADA_CORE'

    z2 = client.get('/api/customer-prefs/zone-check?pincode=521108', headers=h1)
    assert z2.status_code == 200
    assert z2.get_json()['data']['municipal_zone'] == 'VIJAYAWADA_PERI_URBAN'

    z_bad = client.get('/api/customer-prefs/zone-check?pincode=01234', headers=h1)
    assert z_bad.status_code == 400

    # First address auto-defaults to True
    r1 = client.post(
        '/api/customer-prefs/addresses',
        headers=h1,
        json={
            'label': 'HOME',
            'recipient_name': 'Sita Devi',
            'contact_phone': '+91 98765-43210',
            'street_line': 'Flat 401, Sai Towers, Benz Circle',
            'landmark': 'Near Trendset Mall',
            'city': 'Vijayawada',
            'pincode': '520010',
            'floor_and_lift_info': '4th floor, lift available',
        },
    )
    assert r1.status_code == 201
    addr1 = r1.get_json()['data']
    assert addr1['is_default'] is True
    assert addr1['contact_phone'] == '9876543210'
    assert addr1['municipal_zone'] == 'VIJAYAWADA_CORE'

    # Second address defaults to False unless requested
    r2 = client.post(
        '/api/customer-prefs/addresses',
        headers=h1,
        json={
            'label': 'OFFICE',
            'recipient_name': 'Sita Work',
            'contact_phone': '9876543211',
            'street_line': 'Plot 14, Autonagar Industrial Estate',
            'city': 'Vijayawada',
            'pincode': '520007',
        },
    )
    assert r2.status_code == 201
    addr2 = r2.get_json()['data']
    assert addr2['is_default'] is False

    # Atomic default toggle to addr2
    tog = client.post(f"/api/customer-prefs/addresses/{addr2['id']}/set-default", headers=h1)
    assert tog.status_code == 200
    assert tog.get_json()['data']['is_default'] is True

    list_res = client.get('/api/customer-prefs/addresses', headers=h1)
    assert list_res.status_code == 200
    addrs = list_res.get_json()['data']['addresses']
    defaults = [a['id'] for a in addrs if a['is_default']]
    assert defaults == [addr2['id']]

    # Update PIN -> reclassifies municipal zone
    upd = client.put(
        f"/api/customer-prefs/addresses/{addr2['id']}",
        headers=h1,
        json={'pincode': '521139', 'landmark': 'Gannavaram Airport Road'},
    )
    assert upd.status_code == 200
    assert upd.get_json()['data']['municipal_zone'] == 'VIJAYAWADA_PERI_URBAN'

    # Deleting current default promotes addr1 automatically
    dele = client.delete(f"/api/customer-prefs/addresses/{addr2['id']}", headers=h1)
    assert dele.status_code == 200
    fallback = dele.get_json()['data']['fallback_default_address']
    assert fallback['id'] == addr1['id']
    assert fallback['is_default'] is True


def test_household_delegate_ceiling_otp_and_approval_eval(prefs_app):
    with prefs_app.app_context():
        c1_id, _c2_id, _t1_id, _a1_id = _seed_users()

    client = prefs_app.test_client()
    h1 = {'X-User-Id': str(c1_id)}

    # Invalid cap when can_approve_estimates is False -> 400
    bad_cap = client.post(
        '/api/customer-prefs/delegates',
        headers=h1,
        json={
            'full_name': 'Kiran Rao',
            'relationship': 'SIBLING',
            'phone': '9848011220',
            'can_approve_estimates': False,
            'max_approval_limit_inr': '1500.00',
        },
    )
    assert bad_cap.status_code == 400

    # Create 5 active delegates
    created_ids = []
    for idx in range(5):
        res = client.post(
            '/api/customer-prefs/delegates',
            headers=h1,
            json={
                'full_name': f'Delegate {idx}',
                'relationship': 'SPOUSE' if idx == 0 else 'CARETAKER',
                'phone': f'984801122{idx}',
                'can_approve_estimates': (idx == 0),
                'max_approval_limit_inr': '4500.00' if idx == 0 else '0.00',
                'emergency_contact': (idx == 0),
            },
        )
        assert res.status_code == 201
        created_ids.append(res.get_json()['data']['id'])

    # Duplicate phone rejected -> 409
    # (First confirm ceiling blocks 6th delegate -> 409)
    sixth = client.post(
        '/api/customer-prefs/delegates',
        headers=h1,
        json={
            'full_name': 'Sixth Person',
            'relationship': 'PARENT',
            'phone': '9848099999',
            'can_approve_estimates': False,
        },
    )
    assert sixth.status_code == 409

    primary_id = created_ids[0]
    # Invalid OTP -> 400
    assert client.post(
        f'/api/customer-prefs/delegates/{primary_id}/verify-otp',
        headers=h1,
        json={'otp_code': '12ab'},
    ).status_code == 400

    # Before OTP, evaluation denies approval
    pre_eval = client.post(
        f'/api/customer-prefs/delegates/{primary_id}/evaluate-approval',
        headers=h1,
        json={'estimate_amount_inr': '3000.00'},
    )
    assert pre_eval.status_code == 200
    assert pre_eval.get_json()['data']['authorized'] is False
    assert pre_eval.get_json()['data']['reason'] == 'OTP_VERIFICATION_REQUIRED'

    # Verify OTP -> 200
    otp_ok = client.post(
        f'/api/customer-prefs/delegates/{primary_id}/verify-otp',
        headers=h1,
        json={'otp_code': '482910'},
    )
    assert otp_ok.status_code == 200
    assert otp_ok.get_json()['data']['verified_otp_flag'] is True

    # Evaluate within cap & above cap
    eval_ok = client.post(
        f'/api/customer-prefs/delegates/{primary_id}/evaluate-approval',
        headers=h1,
        json={'estimate_amount_inr': '3000.00'},
    )
    assert eval_ok.status_code == 200
    assert eval_ok.get_json()['data']['authorized'] is True
    assert eval_ok.get_json()['data']['remaining_headroom_inr'] == 1500.0

    eval_over = client.post(
        f'/api/customer-prefs/delegates/{primary_id}/evaluate-approval',
        headers=h1,
        json={'estimate_amount_inr': '5000.00'},
    )
    assert eval_over.status_code == 200
    assert eval_over.get_json()['data']['authorized'] is False
    assert eval_over.get_json()['data']['reason'] == 'EXCEEDS_APPROVAL_CAP'

    # Deactivate one delegate -> frees slot, and duplicate active phone check works
    del_res = client.delete(f'/api/customer-prefs/delegates/{created_ids[4]}', headers=h1)
    assert del_res.status_code == 200
    assert del_res.get_json()['data']['active'] is False

    dup_phone = client.post(
        '/api/customer-prefs/delegates',
        headers=h1,
        json={
            'full_name': 'Duplicate Phone',
            'relationship': 'TENANT',
            'phone': '9848011220',
            'can_approve_estimates': False,
        },
    )
    assert dup_phone.status_code == 409


def test_booking_templates_prefill_and_strict_rbac_idor(prefs_app):
    with prefs_app.app_context():
        c1_id, c2_id, t1_id, a1_id = _seed_users()

    client = prefs_app.test_client()
    h1 = {'X-User-Id': str(c1_id)}
    h2 = {'X-User-Id': str(c2_id)}
    ht = {'X-User-Id': str(t1_id)}
    ha = {'X-User-Id': str(a1_id)}

    # Unauthenticated -> 401
    assert client.get('/api/customer-prefs/addresses').status_code == 401

    # Technician RBAC blocked -> 403
    assert client.get('/api/customer-prefs/addresses', headers=ht).status_code == 403
    assert client.get('/api/customer-prefs/delegates', headers=ht).status_code == 403
    assert client.get('/api/customer-prefs/templates', headers=ht).status_code == 403
    assert client.get('/api/customer-prefs/zone-check?pincode=520010', headers=ht).status_code == 403
    assert client.get('/api/customer-prefs/prefill-summary', headers=ht).status_code == 403

    # Customer 1 creates address, delegate & template
    addr_res = client.post(
        '/api/customer-prefs/addresses',
        headers=h1,
        json={
            'label': 'PARENTS',
            'recipient_name': 'Subba Rao',
            'contact_phone': '9988776655',
            'street_line': '12-3 Patamata Lanka',
            'pincode': '520010',
        },
    )
    assert addr_res.status_code == 201
    addr1_id = addr_res.get_json()['data']['id']

    del_res = client.post(
        '/api/customer-prefs/delegates',
        headers=h1,
        json={
            'full_name': 'Anitha',
            'relationship': 'PARENT',
            'phone': '9988776644',
            'can_approve_estimates': True,
            'max_approval_limit_inr': '2000.00',
            'emergency_contact': True,
        },
    )
    assert del_res.status_code == 201
    del1_id = del_res.get_json()['data']['id']

    tpl_res = client.post(
        '/api/customer-prefs/templates',
        headers=h1,
        json={
            'template_name': 'Parents AC Service',
            'appliance_category': 'AC',
            'preferred_slot': 'AFTERNOON',
            'address_id': addr1_id,
            'preferred_language': 'te',
            'special_instructions': 'Call daughter before entry.',
            'call_before_arrival': True,
        },
    )
    assert tpl_res.status_code == 201
    tpl1_id = tpl_res.get_json()['data']['id']
    assert tpl_res.get_json()['data']['preferred_language'] == 'te'

    # Duplicate template name -> 409
    dup_tpl = client.post(
        '/api/customer-prefs/templates',
        headers=h1,
        json={
            'template_name': 'parents ac service',
            'appliance_category': 'AC',
            'preferred_slot': 'MORNING',
            'preferred_language': 'en',
        },
    )
    assert dup_tpl.status_code == 409

    # Prefill summary works
    prefill = client.get('/api/customer-prefs/prefill-summary', headers=h1)
    assert prefill.status_code == 200
    pdata = prefill.get_json()['data']
    assert pdata['default_address']['id'] == addr1_id
    assert pdata['selected_template']['id'] == tpl1_id
    assert len(pdata['emergency_contacts']) == 1

    # Strict IDOR: Customer 2 blocked on all Customer 1 resources -> 403
    assert client.get(f'/api/customer-prefs/addresses/{addr1_id}', headers=h2).status_code == 403
    assert client.put(f'/api/customer-prefs/addresses/{addr1_id}', headers=h2, json={'city': 'Guntur'}).status_code == 403
    assert client.post(f'/api/customer-prefs/addresses/{addr1_id}/set-default', headers=h2).status_code == 403
    assert client.delete(f'/api/customer-prefs/addresses/{addr1_id}', headers=h2).status_code == 403

    assert client.get(f'/api/customer-prefs/delegates/{del1_id}', headers=h2).status_code == 403
    assert client.put(f'/api/customer-prefs/delegates/{del1_id}', headers=h2, json={'full_name': 'Hacker'}).status_code == 403
    assert client.post(f'/api/customer-prefs/delegates/{del1_id}/verify-otp', headers=h2, json={'otp_code': '123456'}).status_code == 403
    assert client.delete(f'/api/customer-prefs/delegates/{del1_id}', headers=h2).status_code == 403

    assert client.get(f'/api/customer-prefs/templates/{tpl1_id}', headers=h2).status_code == 403
    assert client.put(f'/api/customer-prefs/templates/{tpl1_id}', headers=h2, json={'preferred_slot': 'EVENING'}).status_code == 403
    assert client.delete(f'/api/customer-prefs/templates/{tpl1_id}', headers=h2).status_code == 403

    # Customer 2 cannot link a template to Customer 1's address -> 403
    assert client.post(
        '/api/customer-prefs/templates',
        headers=h2,
        json={
            'template_name': 'Cross Customer Template',
            'appliance_category': 'RO_WATER_PURIFIER',
            'preferred_slot': 'MORNING',
            'address_id': addr1_id,
            'preferred_language': 'en',
        },
    ).status_code == 403

    # Customer 2 cannot spoof customer_id in query or payload -> 403
    assert client.get(f'/api/customer-prefs/addresses?customer_id={c1_id}', headers=h2).status_code == 403
    assert client.post(
        '/api/customer-prefs/addresses',
        headers=h2,
        json={
            'customer_id': c1_id,
            'label': 'HOME',
            'recipient_name': 'Spoof',
            'contact_phone': '9000000099',
            'street_line': 'Spoof Street 123',
            'pincode': '520010',
        },
    ).status_code == 403

    # Admin can inspect Customer 1's records cleanly -> 200
    admin_list = client.get(f'/api/customer-prefs/addresses?customer_id={c1_id}', headers=ha)
    assert admin_list.status_code == 200
    assert admin_list.get_json()['data']['count'] == 1
    assert client.get(f'/api/customer-prefs/templates/{tpl1_id}', headers=ha).status_code == 200

    # Customer 1 can update and delete their own template
    upd_tpl = client.put(
        f'/api/customer-prefs/templates/{tpl1_id}',
        headers=h1,
        json={'preferred_slot': 'EVENING', 'preferred_language': 'hi'},
    )
    assert upd_tpl.status_code == 200
    assert upd_tpl.get_json()['data']['preferred_slot'] == 'EVENING'
    assert upd_tpl.get_json()['data']['preferred_language'] == 'hi'

    del_tpl = client.delete(f'/api/customer-prefs/templates/{tpl1_id}', headers=h1)
    assert del_tpl.status_code == 200
