"""
API integration & RBAC tests for Domain 26: Customer Feedback, NPS Surveys & Review Moderation.
"""

import pytest

import backend.domains.customer_feedback.models  # noqa: F401 - ensure cf_* tables register in SQLAlchemy metadata
from backend.domains.customer_feedback.routes import customer_feedback_bp


@pytest.fixture(autouse=True, scope='module')
def _ensure_cf_blueprint(app):
    if 'customer_feedback' not in app.blueprints:
        app.register_blueprint(customer_feedback_bp)


def test_rbac_protects_customer_feedback_endpoints(
    client,
    customer_headers,
    technician_headers,
    admin_headers,
):
    # Unauthenticated
    assert client.get('/api/customer-feedback/templates').status_code == 401
    assert client.post('/api/customer-feedback/surveys', json={}).status_code == 401
    assert client.get('/api/customer-feedback/analytics/overview').status_code == 401

    # Customer cannot access admin routes or technician digest
    assert client.post('/api/customer-feedback/templates', headers=customer_headers, json={}).status_code == 403
    assert client.get('/api/customer-feedback/moderation/queue', headers=customer_headers).status_code == 403
    assert client.get('/api/customer-feedback/detractors', headers=customer_headers).status_code == 403
    assert client.get('/api/customer-feedback/analytics/overview', headers=customer_headers).status_code == 403
    assert client.get('/api/customer-feedback/technician/my-digest', headers=customer_headers).status_code == 403

    # Technician cannot submit customer survey or access admin moderation/detractors
    assert client.post('/api/customer-feedback/surveys', headers=technician_headers, json={}).status_code == 403
    assert client.get('/api/customer-feedback/moderation/queue', headers=technician_headers).status_code == 403
    assert client.get('/api/customer-feedback/technician/my-digest', headers=technician_headers).status_code == 200

    # Admin can view overview and templates
    ov = client.get('/api/customer-feedback/analytics/overview', headers=admin_headers)
    assert ov.status_code == 200
    assert ov.get_json()['data']['nps']['total_responses'] == 0


def test_template_crud_lifecycle(client, admin_headers, customer_headers):
    create_resp = client.post(
        '/api/customer-feedback/templates',
        headers=admin_headers,
        json={
            'template_code': 'TPL-REFRIG-01',
            'title': 'Refrigerator Post-Repair Survey',
            'appliance_segment': 'REFRIGERATOR',
            'nps_question': 'How likely are you to recommend our refrigerator repair specialist?',
            'dimension_weights': {
                'punctuality': 0.25,
                'cleanliness': 0.20,
                'transparency': 0.30,
                'explanation_clarity': 0.25,
            },
            'auto_detractor_threshold': 6,
        },
    )
    assert create_resp.status_code == 201
    tpl = create_resp.get_json()['data']['template']
    tpl_id = tpl['id']
    assert tpl['template_code'] == 'TPL-REFRIG-01'

    # Duplicate code rejected
    dup = client.post(
        '/api/customer-feedback/templates',
        headers=admin_headers,
        json={
            'template_code': 'TPL-REFRIG-01',
            'title': 'Duplicate',
            'nps_question': 'How likely are you to recommend FixConnect?',
        },
    )
    assert dup.status_code == 409

    # Customer can list active templates
    listed = client.get('/api/customer-feedback/templates?active_only=1', headers=customer_headers)
    assert listed.status_code == 200
    assert listed.get_json()['data']['count'] == 1

    # Admin updates template
    upd = client.put(
        f'/api/customer-feedback/templates/{tpl_id}',
        headers=admin_headers,
        json={'auto_detractor_threshold': 5, 'is_active': False},
    )
    assert upd.status_code == 200
    assert upd.get_json()['data']['template']['version'] == 2
    assert upd.get_json()['data']['template']['is_active'] is False

    # Admin deletes template
    deleted = client.delete(f'/api/customer-feedback/templates/{tpl_id}', headers=admin_headers)
    assert deleted.status_code == 200
    assert deleted.get_json()['data']['deleted_id'] == tpl_id


def test_submit_survey_auto_detractor_recovery_and_moderation_workflow(
    client,
    customer_headers,
    technician_headers,
    admin_headers,
):
    # BK-1001 is INSPECTION_COMPLETED (not completed/deferred) -> 400
    not_ready = client.post(
        '/api/customer-feedback/surveys',
        headers=customer_headers,
        json={
            'booking_id': 'BK-1001',
            'nps_score': 9,
            'punctuality_rating': 5,
            'cleanliness_rating': 5,
            'transparency_rating': 5,
            'explanation_clarity_rating': 5,
        },
    )
    assert not_ready.status_code == 400

    # BK-1004 belongs to customer 3, not customer 1 -> 403
    wrong_owner = client.post(
        '/api/customer-feedback/surveys',
        headers=customer_headers,
        json={
            'booking_id': 'BK-1004',
            'nps_score': 8,
            'punctuality_rating': 4,
            'cleanliness_rating': 4,
            'transparency_rating': 4,
            'explanation_clarity_rating': 4,
        },
    )
    assert wrong_owner.status_code == 403

    # BK-1002 belongs to customer 1 (Vivek) and is COMPLETED; submit detractor NPS=3 with PII phone leak
    submit = client.post(
        '/api/customer-feedback/surveys',
        headers=customer_headers,
        json={
            'booking_id': 'BK-1002',
            'channel': 'IN_APP',
            'nps_score': 3,
            'punctuality_rating': 2,
            'cleanliness_rating': 3,
            'transparency_rating': 2,
            'explanation_clarity_rating': 3,
            'review_title': 'Delayed arrival and unclear quote',
            'review_comment': 'Technician arrived late and overcharged. Call me on 9848022334 for refund.',
        },
    )
    assert submit.status_code == 201
    payload = submit.get_json()['data']
    survey = payload['survey']
    mod_ticket = payload['moderation_ticket']
    recovery = payload['detractor_recovery']

    assert survey['nps_category'] == 'DETRACTOR'
    assert survey['is_public_published'] is False
    assert mod_ticket['auto_flagged'] is True
    assert mod_ticket['status'] == 'FLAGGED'
    assert mod_ticket['reason_code'] == 'PII_LEAK'
    assert recovery is not None
    assert recovery['priority'] == 'HIGH'
    assert recovery['status'] == 'OPEN'

    # Duplicate survey on same booking -> 409
    dup_survey = client.post(
        '/api/customer-feedback/surveys',
        headers=customer_headers,
        json={
            'booking_id': 'BK-1002',
            'nps_score': 9,
            'punctuality_rating': 5,
            'cleanliness_rating': 5,
            'transparency_rating': 5,
            'explanation_clarity_rating': 5,
        },
    )
    assert dup_survey.status_code == 409

    # Customer sees own survey in /surveys/my
    my_cust = client.get('/api/customer-feedback/surveys/my', headers=customer_headers)
    assert my_cust.status_code == 200
    assert my_cust.get_json()['data']['count'] == 1

    # Admin resolves detractor recovery: OPEN -> COMPENSATED -> RESOLVED
    rec_id = recovery['id']
    comp_resp = client.post(
        f'/api/customer-feedback/detractors/{rec_id}/resolve',
        headers=admin_headers,
        json={
            'status': 'COMPENSATED',
            'outreach_channel': 'PHONE_CALL',
            'compensation_inr': 300.0,
            'root_cause_category': 'DELAYED_ARRIVAL',
            'resolution_notes': 'Spoke to customer and issued INR 300 goodwill credit.',
        },
    )
    assert comp_resp.status_code == 200
    assert comp_resp.get_json()['data']['recovery']['status'] == 'COMPENSATED'

    res_resp = client.post(
        f'/api/customer-feedback/detractors/{rec_id}/resolve',
        headers=admin_headers,
        json={
            'status': 'RESOLVED',
            'follow_up_nps_score': 8,
            'resolution_notes': 'Customer confirmed credit received and issue closed.',
        },
    )
    assert res_resp.status_code == 200
    assert res_resp.get_json()['data']['recovery']['status'] == 'RESOLVED'
    assert res_resp.get_json()['data']['recovery']['follow_up_nps_score'] == 8

    # Admin moderates review: FLAGGED -> APPROVED with PII redaction
    ticket_id = mod_ticket['id']
    mod_resp = client.post(
        f'/api/customer-feedback/moderation/{ticket_id}/decision',
        headers=admin_headers,
        json={
            'status': 'APPROVED',
            'reason_code': 'PII_LEAK',
            'apply_redaction': True,
            'moderator_notes': 'Redacted phone number and approved constructive review.',
        },
    )
    assert mod_resp.status_code == 200
    assert mod_resp.get_json()['data']['ticket']['status'] == 'APPROVED'
    assert mod_resp.get_json()['data']['is_public_published'] is True
    assert '[REDACTED_PHONE]' in mod_resp.get_json()['data']['ticket']['redacted_comment']

    # Admin analytics overview & CSV/JSON export
    overview = client.get('/api/customer-feedback/analytics/overview', headers=admin_headers)
    assert overview.status_code == 200
    ov_data = overview.get_json()['data']
    assert ov_data['nps']['total_responses'] == 1
    assert ov_data['nps']['detractors'] == 1
    assert ov_data['detractor_summary']['recovery_rate_pct'] == 100.0
    assert ov_data['detractor_summary']['total_compensation_inr'] == 300.0

    csv_resp = client.get('/api/customer-feedback/analytics/export?dataset=responses&format=csv', headers=admin_headers)
    assert csv_resp.status_code == 200
    assert 'text/csv' in csv_resp.content_type
    assert 'BK-1002' in csv_resp.get_data(as_text=True)

    json_exp = client.get('/api/customer-feedback/analytics/export?dataset=detractors&format=json', headers=admin_headers)
    assert json_exp.status_code == 200
    assert len(json_exp.get_json()['data']['data']) == 1

    # Admin technician digest shows Technician #2 (BK-1002 technician)
    digest = client.get('/api/customer-feedback/technician/digest', headers=admin_headers)
    assert digest.status_code == 200
    assert digest.get_json()['data']['technician_count'] == 1
    assert digest.get_json()['data']['leaderboard'][0]['technician_id'] == 2

    # Technician #1 (user_id=4) has 0 surveys in my-digest
    tech_digest = client.get('/api/customer-feedback/technician/my-digest', headers=technician_headers)
    assert tech_digest.status_code == 200
    assert tech_digest.get_json()['data']['digest']['response_count'] == 0
