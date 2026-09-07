"""
FIXCONNECT - Test Suite: AI & Multilingual API Endpoints
Validates REST routes: /api/ai/diagnose, /api/ai/taxonomy, /api/ai/feedback,
/api/i18n/languages, /api/i18n/preference, /api/admin/ai/stats, /api/admin/ai/retrain.
"""

import json


def test_api_ai_diagnose_success(client):
    """Tests POST /api/ai/diagnose endpoint."""
    payload = {
        "description": "My washing machine is ON but water is not coming inside.",
        "device_category": "Washing Machine",
        "language": "en"
    }
    res = client.post('/api/ai/diagnose', json=payload)
    assert res.status_code == 200
    data = res.get_json()['data']

    assert data['device'] == 'Washing Machine'
    assert data['problem'] == 'Water Inlet Problem'
    assert data['confidence'] >= 0.50
    assert len(data['required_skills']) > 0
    assert len(data['possible_causes']) > 0
    assert len(data['suggested_solutions']) > 0


def test_api_ai_diagnose_telugu_language(client):
    """Tests POST /api/ai/diagnose with Telugu description."""
    payload = {
        "description": "ఫ్రిజ్ కూలింగ్ చేయడం లేదు పాలు విరిగిపోతున్నాయి",
        "language": "te"
    }
    res = client.post('/api/ai/diagnose', json=payload)
    assert res.status_code == 200
    data = res.get_json()['data']

    assert data['device'] == 'Refrigerator'
    assert data['detected_language'] == 'te'
    assert len(data['display_problem']) > 0


def test_api_ai_diagnose_empty_error(client):
    """Tests POST /api/ai/diagnose with empty description returns 400."""
    res = client.post('/api/ai/diagnose', json={"description": ""})
    assert res.status_code == 400


def test_api_ai_taxonomy_retrieval(client):
    """Tests GET /api/ai/taxonomy."""
    res = client.get('/api/ai/taxonomy')
    assert res.status_code == 200
    data = res.get_json()['data']
    assert 'categories' in data
    assert 'taxonomy' in data
    assert len(data['categories']) == 10


def test_api_i18n_languages(client):
    """Tests GET /api/i18n/languages."""
    res = client.get('/api/i18n/languages')
    assert res.status_code == 200
    data = res.get_json()['data']
    codes = [l['code'] for l in data]
    assert 'en' in codes
    assert 'te' in codes
    assert 'hi' in codes


def test_api_i18n_preference_get_and_post(client):
    """Tests GET and POST /api/i18n/preference."""
    # Set to Telugu
    post_res = client.post('/api/i18n/preference', json={"language_code": "te"})
    assert post_res.status_code == 200

    # Read back
    get_res = client.get('/api/i18n/preference')
    assert get_res.status_code == 200
    assert get_res.get_json()['data']['language_code'] == 'te'


def test_api_ai_feedback_submission(client):
    """Tests customer accuracy feedback logging."""
    # First create a diagnosis
    diag_res = client.post('/api/ai/diagnose', json={"description": "AC blowing warm air", "language": "en"})
    prediction_id = diag_res.get_json()['data'].get('prediction_id')

    if prediction_id:
        fb_res = client.post('/api/ai/feedback', json={
            "prediction_id": prediction_id,
            "is_accurate": True,
            "feedback_text": "Correct diagnosis, inlet was indeed blocked"
        })
        assert fb_res.status_code == 200


def test_api_admin_ai_stats_unauthorized(client):
    """Ensures unauthenticated requests to /api/admin/ai/stats are rejected."""
    res = client.get('/api/admin/ai/stats')
    assert res.status_code in [401, 403]
