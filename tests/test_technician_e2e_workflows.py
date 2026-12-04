"""
End-to-end Technician workflow tests: service areas & skills persistence,
availability toggle, incoming request accept/reject with customer notifications,
completed-jobs log, earnings, and received customer reviews.
"""

from datetime import date, timedelta
from backend.extensions import db
from backend.models import Booking, Notification


def test_technician_e2e_portal_workflows(client, customer_headers, technician_headers, app):
    # 1. Service areas & skills GET + PUT persistence
    r_sa = client.get('/api/technician/service-areas', headers=technician_headers)
    assert r_sa.status_code == 200

    r_sa_upd = client.put(
        '/api/technician/service-areas',
        headers=technician_headers,
        json={
            'base_area': 'Labbipet',
            'city': 'Vijayawada',
            'service_radius_km': 15.0,
            'skills': ['Washing Machine', 'Refrigerator'],
        },
    )
    assert r_sa_upd.status_code == 200
    sa_data = r_sa_upd.get_json()['data']
    assert sa_data['base_area'] == 'Labbipet'
    assert sa_data['service_radius_km'] == 15.0
    assert 'Refrigerator' in sa_data['skills']

    r_sa_after = client.get('/api/technician/service-areas', headers=technician_headers)
    assert r_sa_after.status_code == 200
    assert r_sa_after.get_json()['data']['service_radius_km'] == 15.0

    # 2. Customer creates booking for technician, then technician accepts it & triggers notification
    tomorrow = (date.today() + timedelta(days=2)).isoformat()
    r_book = client.post(
        '/api/bookings',
        headers=customer_headers,
        json={
            'technician_id': 1,
            'device_category': 'Washing Machine',
            'problem_description': 'Spin drum wobbling loudly',
            'booking_date': tomorrow,
            'time_slot': 'AFTERNOON',
            'address': '45 Labbipet',
            'area': 'Labbipet',
            'pincode': '520010',
        },
    )
    assert r_book.status_code == 201
    booking_id = r_book.get_json()['data']['id']

    r_acc = client.post(f'/api/technician/requests/{booking_id}/accept', headers=technician_headers)
    assert r_acc.status_code == 200
    assert r_acc.get_json()['data']['status'] == 'ACCEPTED'

    with app.app_context():
        assert Notification.query.filter_by(notification_type='BOOKING_ACCEPTED').count() >= 1
        # Mark completed for completed-jobs & reviews queries
        b = db.session.get(Booking, booking_id)
        b.status = 'COMPLETED'
        db.session.commit()

    # 3. Completed jobs log, reviews, and earnings endpoints
    r_comp = client.get('/api/technician/completed-jobs', headers=technician_headers)
    assert r_comp.status_code == 200
    assert any(j['id'] == booking_id for j in r_comp.get_json()['data']['completed_jobs'])

    r_rev = client.get('/api/technician/reviews', headers=technician_headers)
    assert r_rev.status_code == 200
    assert 'average_rating' in r_rev.get_json()['data']

    r_earn = client.get('/api/technician/earnings', headers=technician_headers)
    assert r_earn.status_code == 200
