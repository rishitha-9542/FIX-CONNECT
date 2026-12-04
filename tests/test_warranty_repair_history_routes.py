"""
Integration tests for warranty certificates, tamper-evident hash verification,
claim workflow transitions, and repair history portfolio routes.
"""

from datetime import datetime, timedelta
from backend.extensions import db
from backend.models import (
    Booking,
    Customer,
    Technician,
    User,
    WarrantyCertificate,
    WarrantyClaimEvent,
)


def _seed_warranty_portfolio(app):
    with app.app_context():
        cust_user = User(email='warr_cust@test.com', phone='9200000101', role='CUSTOMER', password_hash='hash123')
        other_user = User(email='warr_other@test.com', phone='9200000102', role='CUSTOMER', password_hash='hash123')
        tech_user = User(email='warr_tech@test.com', phone='9200000103', role='TECHNICIAN', password_hash='hash123')
        admin_user = User(email='warr_admin@test.com', phone='9200000104', role='ADMIN', password_hash='hash123')
        db.session.add_all([cust_user, other_user, tech_user, admin_user])
        db.session.flush()

        cust = Customer(
            user_id=cust_user.id,
            name='Warranty Customer',
            address='55 Governorpet',
            area='Governorpet',
            pincode='520002',
        )
        other_cust = Customer(
            user_id=other_user.id,
            name='Other Customer',
            address='12 One Town',
            area='One Town',
            pincode='520001',
        )
        tech = Technician(user_id=tech_user.id, name='Warranty Tech', is_verified=True, rating=4.9)
        db.session.add_all([cust, other_cust, tech])
        db.session.flush()

        booking = Booking(
            id='BK-WARR-801',
            customer_id=cust.id,
            technician_id=tech.id,
            device_category='Refrigerator',
            device_brand='Samsung',
            device_model='RT34',
            problem_description='Replaced defrost heater and bimetal thermostat',
            booking_date=datetime.utcnow().date(),
            time_slot='AFTERNOON',
            status='COMPLETED',
            customer_address='55 Governorpet',
            customer_area='Governorpet',
            customer_pincode='520002',
            customer_lat=16.51,
            customer_lon=80.62,
            updated_at=datetime.utcnow() - timedelta(days=5),
        )
        db.session.add(booking)
        db.session.commit()

        return {
            'customer_uid': str(cust_user.id),
            'other_uid': str(other_user.id),
            'admin_uid': str(admin_user.id),
            'booking_id': booking.id,
        }


def test_warranty_certificate_lifecycle_idor_and_claim_events(client, app):
    ctx = _seed_warranty_portfolio(app)

    # 1. Other customer cannot issue certificate for another user's booking
    r_forbidden = client.post(
        f"/api/warranty/certificates/{ctx['booking_id']}",
        headers={'X-User-Id': ctx['other_uid']},
        json={},
    )
    assert r_forbidden.status_code == 403

    # 2. Owner issues certificate cleanly
    r_issue = client.post(
        f"/api/warranty/certificates/{ctx['booking_id']}",
        headers={'X-User-Id': ctx['customer_uid']},
        json={'parts_covered': 'Defrost heater & thermostat'},
    )
    assert r_issue.status_code == 201
    cert = r_issue.get_json()['data']
    cert_id = cert['certificate_id']
    assert cert_id.startswith('WARCERT-')
    assert cert['status'] == 'ACTIVE'

    # 3. Public verification validates hash digest
    r_verify = client.get(f"/api/warranty/certificates/{cert_id}/verify")
    assert r_verify.status_code == 200
    ver = r_verify.get_json()['data']
    assert ver['hash_verified'] is True
    assert ver['is_warranty_active'] is True

    # 4. File warranty repeat problem and verify portfolio + claim_count bump
    r_repeat = client.post(
        '/api/complaints/repeat-problem',
        headers={'X-User-Id': ctx['customer_uid']},
        json={'booking_id': ctx['booking_id'], 'description': 'Frost buildup returned after 5 days'},
    )
    assert r_repeat.status_code == 201
    claim_id = r_repeat.get_json()['data']['claim_id']

    # 5. Admin advances claim workflow and logs WarrantyClaimEvent
    r_adv = client.post(
        f"/api/warranty/claims/{claim_id}/advance",
        headers={'X-User-Id': ctx['admin_uid']},
        json={'status': 'REVISIT_SCHEDULED', 'notes': 'Zero-fee revisit slot confirmed'},
    )
    assert r_adv.status_code == 200
    adv_data = r_adv.get_json()['data']
    assert adv_data['status'] == 'REVISIT_SCHEDULED'
    assert len(adv_data['events']) >= 2

    # 6. Portfolio unifies completed bookings, certificates, and claims
    r_port = client.get('/api/warranty/portfolio', headers={'X-User-Id': ctx['customer_uid']})
    assert r_port.status_code == 200
    port = r_port.get_json()['data']
    assert port['summary']['total_repairs'] >= 1
    assert port['summary']['issued_certificates'] >= 1
    assert any(r['booking_id'] == ctx['booking_id'] for r in port['repairs'])

    with app.app_context():
        persisted_cert = db.session.get(WarrantyCertificate, cert_id)
        assert persisted_cert.claim_count == 1
        assert persisted_cert.status == 'CLAIMED'
        assert WarrantyClaimEvent.query.filter_by(claim_id=claim_id).count() >= 2
