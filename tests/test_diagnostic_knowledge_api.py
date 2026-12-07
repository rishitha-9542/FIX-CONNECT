"""
Unit & API integration tests for Diagnostic Knowledge Graph (Domain 51).
"""

import pytest
from backend.domains.diagnostic_knowledge.affinity_engine import compute_posterior_affinity
from backend.domains.diagnostic_knowledge.validators import DiagnosticKnowledgeError, validate_hypothesis_payload


def test_posterior_affinity_updates_upward_with_matches():
    low_evidence = compute_posterior_affinity(0.5, 0, 0)
    assert low_evidence == 0.5
    confirmed = compute_posterior_affinity(0.5, 8, 8)
    assert confirmed > 0.8


def test_hypothesis_validator_rejects_bad_confidence():
    with pytest.raises(DiagnosticKnowledgeError):
        validate_hypothesis_payload({'symptom_id': 1, 'root_cause': 'Faulty cap', 'recommended_part_sku': 'CAP-45', 'confidence_prior': 1.5})


def test_diagnostic_knowledge_symptom_recommendation_and_outcome(client, admin_headers, technician_headers):
    r_sym = client.post(
        '/api/diagnostic-knowledge/symptoms',
        headers=admin_headers,
        json={'symptom_code': 'SYM-WM-NODRAIN', 'device_category': 'WASHING_MACHINE', 'symptom_title': 'Drum not draining water', 'severity_hint': 'HIGH'},
    )
    assert r_sym.status_code == 201
    sym_id = r_sym.get_json()['data']['id']

    r_hyp = client.post(
        '/api/diagnostic-knowledge/hypotheses',
        headers=admin_headers,
        json={'fault_code': 'FLT-DPUMP', 'symptom_id': sym_id, 'root_cause': 'Clogged drain pump impeller', 'recommended_part_sku': 'PMP-LG-DR24', 'estimated_labor_mins': 35, 'confidence_prior': 0.72},
    )
    assert r_hyp.status_code == 201
    node_id = r_hyp.get_json()['data']['id']

    client.post(
        '/api/diagnostic-knowledge/outcomes',
        headers=technician_headers,
        json={'booking_id': 912, 'fault_node_id': node_id, 'actual_part_used': 'PMP-LG-DR24', 'first_time_fix': True},
    )

    r_rec = client.get('/api/diagnostic-knowledge/recommend/SYM-WM-NODRAIN', headers=technician_headers)
    assert r_rec.status_code == 200
    top = r_rec.get_json()['data']['recommendations'][0]
    assert top['recommended_part_sku'] == 'PMP-LG-DR24'
    assert top['posterior_confidence'] > 0.72
