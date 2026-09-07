"""
FIXCONNECT - Reliability & Penalty Tests
Verifies reliability score computation, no-show penalties, and governance triggers.
"""

from backend.services.reliability_service import ReliabilityService
from backend.models import Technician, Reliability


def test_reliability_metrics_lookup(client):
    """Retrieves reliability scorecard for technician Ravi Kumar."""
    res = client.get('/api/reliability/1')
    assert res.status_code == 200
    data = res.get_json()['data']
    assert data['technician_id'] == 1
    assert data['reliability_score'] == 92


def test_no_show_penalty_deduction(client, customer_headers):
    """Reporting technician no-show deducts 15 points from reliability score."""
    rel = ReliabilityService.get_or_create_reliability(1)
    initial_score = rel.reliability_score

    # Report no-show on booking BK-1001
    res = client.post('/api/reliability/report-no-show', json={
        'booking_id': 'BK-1001',
        'reason': 'Did not show up after 2 hours waiting'
    }, headers=customer_headers)

    assert res.status_code == 200
    new_score = res.get_json()['data']['technician_new_score']
    assert new_score < initial_score
    assert (initial_score - new_score) >= 15
