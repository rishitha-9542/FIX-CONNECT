"""
End-to-end tests for Admin Operations Console workflows:
dashboard analytics, customer/technician status governance, reliability enforcement,
booking oversight & reassignment, knowledge base CRUD, and platform settings persistence.
"""

from datetime import date, timedelta
from backend.extensions import db
from backend.models import Booking, Technician, Notification


def test_admin_e2e_governance_and_operations(client, admin_headers, customer_headers, technician_headers, app):
    # 1. Dashboard includes KPIs + live analytics breakdown
    r_dash = client.get('/api/admin/dashboard', headers=admin_headers)
    assert r_dash.status_code == 200
    dash = r_dash.get_json()['data']
    assert 'kpis' in dash and 'analytics' in dash
    assert 'active_technicians' in dash['kpis']

    # Non-admin RBAC enforcement
    r_forbidden = client.get('/api/admin/dashboard', headers=customer_headers)
    assert r_forbidden.status_code == 403

    # 2. Customer list & status governance toggle
    r_custs = client.get('/api/admin/customers', headers=admin_headers)
    assert r_custs.status_code == 200
    customers = r_custs.get_json()['data']
    assert len(customers) >= 1
    cust_id = customers[0]['id']

    r_cust_susp = client.post(
        f'/api/admin/customers/{cust_id}/status',
        headers=admin_headers,
        json={'status': 'SUSPENDED'},
    )
    assert r_cust_susp.status_code == 200

    r_cust_act = client.post(
        f'/api/admin/customers/{cust_id}/status',
        headers=admin_headers,
        json={'status': 'ACTIVE'},
    )
    assert r_cust_act.status_code == 200

    # 3. Create booking then test admin booking list + reassignment + cancel
    tomorrow = (date.today() + timedelta(days=2)).isoformat()
    r_book = client.post(
        '/api/bookings',
        headers=customer_headers,
        json={
            'technician_id': 1,
            'device_category': 'Washing Machine',
            'problem_description': 'Motor overheating during spin cycle',
            'booking_date': tomorrow,
            'time_slot': 'MORNING',
            'address': '18 Benz Circle',
            'area': 'Benz Circle',
            'pincode': '520010',
        },
    )
    assert r_book.status_code == 201
    booking_id = r_book.get_json()['data']['id']

    with app.app_context():
        alt_tech = Technician.query.filter(Technician.id != 1, Technician.status == 'ACTIVE').first()
        alt_tech_id = alt_tech.id if alt_tech else 1

    r_re = client.post(
        f'/api/admin/bookings/{booking_id}/reassign',
        headers=admin_headers,
        json={'technician_id': alt_tech_id, 'reason': 'Load balancing'},
    )
    assert r_re.status_code == 200
    assert r_re.get_json()['data']['technician_id'] == alt_tech_id

    r_bk_list = client.get('/api/admin/bookings?q=Benz', headers=admin_headers)
    assert r_bk_list.status_code == 200
    assert any(b['id'] == booking_id for b in r_bk_list.get_json()['data']['bookings'])

    r_can = client.post(
        f'/api/admin/bookings/{booking_id}/cancel',
        headers=admin_headers,
        json={'reason': 'Customer requested admin cancellation'},
    )
    assert r_can.status_code == 200
    assert r_can.get_json()['data']['status'] == 'CANCELLED'

    # 4. Reliability WARN + PENALIZE workflow
    r_warn = client.post(
        '/api/admin/technicians/1/reliability',
        headers=admin_headers,
        json={'action': 'WARN', 'reason': 'Delayed ETA confirmation'},
    )
    assert r_warn.status_code == 200
    assert r_warn.get_json()['data']['warning_count'] >= 1

    r_pen = client.post(
        '/api/admin/technicians/1/reliability',
        headers=admin_headers,
        json={'action': 'PENALIZE', 'penalty_points': 5, 'reason': 'Late arrival'},
    )
    assert r_pen.status_code == 200
    assert r_pen.get_json()['data']['reliability_score'] <= 95

    with app.app_context():
        assert Notification.query.filter_by(notification_type='RELIABILITY_ACTION').count() >= 2

    # 5. Knowledge Base create + list + delete
    r_kb_add = client.post(
        '/api/admin/knowledge-base/problems',
        headers=admin_headers,
        json={
            'category_name': 'Washing Machine',
            'symptom': 'Drum sensor calibration error',
            'possible_causes': 'Loose hall sensor harness',
            'basic_checks': 'Restart cycle and verify load balance',
            'severity': 'HIGH',
        },
    )
    assert r_kb_add.status_code == 201
    prob_id = r_kb_add.get_json()['data']['id']

    r_kb_get = client.get('/api/admin/knowledge-base', headers=admin_headers)
    assert r_kb_get.status_code == 200
    assert any(p['id'] == prob_id for p in r_kb_get.get_json()['data']['problems'])

    r_kb_del = client.delete(f'/api/admin/knowledge-base/problems/{prob_id}', headers=admin_headers)
    assert r_kb_del.status_code == 200

    # 6. Platform Settings GET / PUT + zero booking fee invariant
    r_set_bad = client.put(
        '/api/admin/settings',
        headers=admin_headers,
        json={'booking_fee_inr': 50},
    )
    assert r_set_bad.status_code == 400

    r_set_ok = client.put(
        '/api/admin/settings',
        headers=admin_headers,
        json={'booking_fee_inr': 0, 'inspection_fee_inr': 249, 'warranty_days': 45},
    )
    assert r_set_ok.status_code == 200
    assert r_set_ok.get_json()['data']['inspection_fee_inr'] == 249.0

    r_set_get = client.get('/api/admin/settings', headers=admin_headers)
    assert r_set_get.status_code == 200
    assert r_set_get.get_json()['data']['warranty_days'] == 45
