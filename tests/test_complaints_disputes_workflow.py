"""
Integration tests for complaints, SLA escalation logs, evidence binders,
participant access control, and compensation voucher persistence.
"""

from datetime import datetime, timedelta
from backend.extensions import db
from backend.models import (
    Booking,
    Complaint,
    ComplaintEscalationLog,
    ComplaintCompensationVoucher,
    Customer,
    Technician,
    User,
)


def _seed_complaint_scenario(app):
    with app.app_context():
        cust_user = User(email='cmp_cust@test.com', phone='9100000101', role='CUSTOMER', password_hash='test_hash')
        other_user = User(email='cmp_other@test.com', phone='9100000102', role='CUSTOMER', password_hash='test_hash')
        tech_user = User(email='cmp_tech@test.com', phone='9100000103', role='TECHNICIAN', password_hash='test_hash')
        admin_user = User(email='cmp_admin@test.com', phone='9100000104', role='ADMIN', password_hash='test_hash')
        db.session.add_all([cust_user, other_user, tech_user, admin_user])
        db.session.flush()

        customer = Customer(
            user_id=cust_user.id,
            name='Complaint Cust',
            address='12 HSR Sector 1',
            area='HSR Layout',
            pincode='560102',
        )
        other_customer = Customer(
            user_id=other_user.id,
            name='Other Cust',
            address='22 BTM Layout',
            area='BTM',
            pincode='560076',
        )
        tech = Technician(
            user_id=tech_user.id,
            name='Complaint Tech',
            is_verified=True,
            rating=4.7,
        )
        db.session.add_all([customer, other_customer, tech])
        db.session.flush()

        booking = Booking(
            id='BK-CMP-901',
            customer_id=customer.id,
            technician_id=tech.id,
            device_category='AC',
            device_brand='LG',
            problem_description='Cooling coil leak after service',
            booking_date=datetime.utcnow().date(),
            time_slot='MORNING',
            status='COMPLETED',
            customer_address='HSR Layout',
            customer_area='South',
            customer_pincode='560102',
            customer_lat=12.91,
            customer_lon=77.64,
        )
        db.session.add(booking)
        db.session.commit()

        return {
            'customer_uid': str(cust_user.id),
            'other_uid': str(other_user.id),
            'tech_uid': str(tech_user.id),
            'admin_uid': str(admin_user.id),
            'booking_id': booking.id,
        }


def test_complaint_lifecycle_idor_escalation_binder_and_voucher(client, app):
    ctx = _seed_complaint_scenario(app)

    # 1. Customer files complaint
    resp = client.post(
        '/api/complaints',
        headers={'X-User-Id': ctx['customer_uid']},
        json={
            'booking_id': ctx['booking_id'],
            'category': 'FALSE_COMPLETION',
            'description': 'Water leakage and burning smell noticed immediately after departure',
        },
    )
    assert resp.status_code == 201
    complaint_id = resp.get_json()['data']['id']

    # 2. Unrelated customer blocked from viewing complaint details or evidence binder (IDOR protection)
    r_idor = client.get(
        f'/api/complaints/{complaint_id}',
        headers={'X-User-Id': ctx['other_uid']},
    )
    assert r_idor.status_code == 403

    r_binder_idor = client.get(
        f'/api/complaints/{complaint_id}/evidence-binder',
        headers={'X-User-Id': ctx['other_uid']},
    )
    assert r_binder_idor.status_code == 403

    # Non-admin participant cannot alter status directly via /update
    r_bad_status = client.post(
        f'/api/complaints/{complaint_id}/update',
        headers={'X-User-Id': ctx['customer_uid']},
        json={'message': 'Forcing closed status', 'status_change': 'RESOLVED'},
    )
    assert r_bad_status.status_code == 403

    # 3. Customer can retrieve evidence binder without AttributeError (fixed .name/.user.phone/.device_category)
    r_binder = client.get(
        f'/api/complaints/{complaint_id}/evidence-binder',
        headers={'X-User-Id': ctx['customer_uid']},
    )
    assert r_binder.status_code == 200
    binder = r_binder.get_json()['data']
    assert binder['customer']['name'] == 'Complaint Cust'
    assert binder['customer']['phone'] == '9100000101'
    assert binder['technician']['name'] == 'Complaint Tech'
    assert binder['booking_details']['device_category'] == 'AC'

    # 4. Admin escalates and persists ComplaintEscalationLog
    r_esc = client.post(
        f'/api/complaints/{complaint_id}/escalate',
        headers={'X-User-Id': ctx['admin_uid']},
        json={'target_level': 'LEVEL_2_OPERATIONS_HEAD', 'reason': 'Electrical/fire safety keywords triggered'},
    )
    assert r_esc.status_code == 200
    esc_data = r_esc.get_json()['data']
    assert esc_data['complaint']['status'] == 'ESCALATED'
    assert esc_data['escalation']['to_level'] == 'LEVEL_2_OPERATIONS_HEAD'

    # 5. Admin resolves with persisted SLA compensation voucher
    r_res = client.post(
        f'/api/complaints/{complaint_id}/resolve',
        headers={'X-User-Id': ctx['admin_uid']},
        json={
            'resolution_notes': 'Dispatched senior supervisor and waived revisit charges',
            'issue_compensation': True,
        },
    )
    assert r_res.status_code == 200
    res_data = r_res.get_json()['data']
    assert res_data['status'] == 'RESOLVED'
    assert res_data['compensation_voucher']['voucher_code'].startswith('FIXCMP-')

    # 6. Admin list endpoint reflects enriched status, SLA, and persisted voucher
    r_list = client.get(
        '/api/complaints?status=RESOLVED',
        headers={'X-User-Id': ctx['admin_uid']},
    )
    assert r_list.status_code == 200
    listed = r_list.get_json()['data']
    assert listed['summary']['total'] >= 1
    assert any(item['id'] == complaint_id for item in listed['complaints'])

    with app.app_context():
        assert ComplaintEscalationLog.query.filter_by(complaint_id=complaint_id).count() == 1
        assert ComplaintCompensationVoucher.query.filter_by(complaint_id=complaint_id).count() == 1


def test_automated_sla_escalation_sweep_persists_breach_log(client, app):
    ctx = _seed_complaint_scenario(app)

    # Create complaint and backdate created_at beyond SLA breach threshold
    resp = client.post(
        '/api/complaints',
        headers={'X-User-Id': ctx['customer_uid']},
        json={
            'booking_id': ctx['booking_id'],
            'category': 'TECHNICIAN_NO_SHOW',
            'description': 'Technician did not arrive in slot',
        },
    )
    complaint_id = resp.get_json()['data']['id']

    with app.app_context():
        comp = db.session.get(Complaint, complaint_id)
        comp.created_at = datetime.utcnow() - timedelta(hours=10)
        db.session.commit()

    r_sweep = client.post(
        '/api/complaints/sla-sweep',
        headers={'X-User-Id': ctx['admin_uid']},
    )
    assert r_sweep.status_code == 200
    sweep = r_sweep.get_json()['data']
    assert sweep['breached_complaints'] >= 1
    assert sweep['promoted_to_escalated'] >= 1

    with app.app_context():
        comp = db.session.get(Complaint, complaint_id)
        assert comp.status == 'ESCALATED'
        logs = ComplaintEscalationLog.query.filter_by(complaint_id=complaint_id).all()
        assert len(logs) == 1
        assert logs[0].sla_breached is True
