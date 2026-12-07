"""
Unit & API integration tests for Audit Compliance & Privacy DSAR (Domain 50).
"""

import pytest
from backend.domains.audit_compliance.validators import AuditComplianceError, validate_policy_payload


def test_policy_validator_enforces_retention_bounds():
    with pytest.raises(AuditComplianceError):
        validate_policy_payload({'data_category': 'PII', 'retention_days': 5, 'purge_action': 'ANONYMIZE'})


def test_audit_compliance_policy_consent_dsar_and_purge_workflow(client, admin_headers, customer_headers):
    r_pol = client.post(
        '/api/audit-compliance/policies',
        headers=admin_headers,
        json={'policy_code': 'POL-VOICE-90', 'data_category': 'SUPPORT_RECORDINGS', 'retention_days': 90, 'purge_action': 'ANONYMIZE'},
    )
    assert r_pol.status_code == 201
    pol_id = r_pol.get_json()['data']['id']

    r_cns = client.post(
        '/api/audit-compliance/consents',
        headers=customer_headers,
        json={'user_id': 1, 'purpose_code': 'WHATSAPP_REMINDERS', 'granted': True, 'version_tag': 'v2.4'},
    )
    assert r_cns.status_code == 201

    r_dsar = client.post('/api/audit-compliance/dsar', headers=customer_headers, json={'user_id': 1, 'request_type': 'ERASURE'})
    assert r_dsar.status_code == 201
    dsar_id = r_dsar.get_json()['data']['id']

    r_proc = client.post(f'/api/audit-compliance/dsar/{dsar_id}/status', headers=admin_headers, json={'status': 'COMPLETED'})
    assert r_proc.status_code == 200 and r_proc.get_json()['data']['status'] == 'COMPLETED'

    r_prg = client.post('/api/audit-compliance/purge', headers=admin_headers, json={'policy_id': pol_id, 'records_redacted': 420})
    assert r_prg.status_code == 201 and r_prg.get_json()['data']['records_redacted'] == 420
