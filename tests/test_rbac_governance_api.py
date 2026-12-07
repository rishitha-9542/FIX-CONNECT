"""
API integration & RBAC tests for Fine-Grained RBAC Matrix & Maker-Checker Governance
(/api/rbac-governance/*).
"""

import pytest

from backend.app import create_app
import backend.domains.rbac_governance.models  # noqa: F401 - register ORM metadata
from backend.domains.rbac_governance.routes import rbac_governance_bp
from backend.extensions import db
from backend.models import User


@pytest.fixture()
def rg_app():
    app = create_app('testing')
    if 'rbac_governance' not in app.blueprints:
        app.register_blueprint(rbac_governance_bp)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_users():
    cust = User(email='rg.cust@fixconnect.test', phone='9092000001', password_hash='x', role='CUSTOMER', status='ACTIVE')
    tech = User(email='rg.tech@fixconnect.test', phone='9092000002', password_hash='x', role='TECHNICIAN', status='ACTIVE')
    maker_adm = User(email='rg.maker@fixconnect.test', phone='9092000003', password_hash='x', role='ADMIN', status='ACTIVE')
    checker1 = User(email='rg.chk1@fixconnect.test', phone='9092000004', password_hash='x', role='ADMIN', status='ACTIVE')
    checker2 = User(email='rg.chk2@fixconnect.test', phone='9092000005', password_hash='x', role='ADMIN', status='ACTIVE')
    db.session.add_all([cust, tech, maker_adm, checker1, checker2])
    db.session.commit()
    return cust.id, tech.id, maker_adm.id, checker1.id, checker2.id


def test_rbac_blocks_non_admin_governance_endpoints(rg_app):
    with rg_app.app_context():
        cust_id, tech_id, maker_id, _, _ = _seed_users()

    client = rg_app.test_client()

    assert client.get('/api/rbac-governance/overview').status_code == 401
    assert client.get('/api/rbac-governance/overview', headers={'X-User-Id': str(cust_id)}).status_code == 403
    assert client.get('/api/rbac-governance/overview', headers={'X-User-Id': str(tech_id)}).status_code == 403
    assert client.post('/api/rbac-governance/matrix', headers={'X-User-Id': str(tech_id)}, json={}).status_code == 403

    # Non-admin cannot evaluate another user's capability, but CAN evaluate their own
    other_eval = client.post(
        '/api/rbac-governance/evaluate',
        headers={'X-User-Id': str(cust_id)},
        json={'user_id': tech_id, 'permission_key': 'bookings.status.view'},
    )
    assert other_eval.status_code == 403

    self_eval = client.post(
        '/api/rbac-governance/evaluate',
        headers={'X-User-Id': str(cust_id)},
        json={'permission_key': 'bookings.status.view'},
    )
    assert self_eval.status_code == 200
    assert self_eval.get_json()['data']['evaluation']['allowed'] is False

    ok = client.get('/api/rbac-governance/overview', headers={'X-User-Id': str(maker_id)})
    assert ok.status_code == 200


def test_matrix_crud_diff_grants_and_effective_evaluation(rg_app):
    with rg_app.app_context():
        _, tech_id, adm_id, _, _ = _seed_users()

    client = rg_app.test_client()
    headers = {'X-User-Id': str(adm_id)}

    # Create role matrix rule for TECHNICIAN
    created = client.post(
        '/api/rbac-governance/matrix',
        headers=headers,
        json={
            'role_name': 'TECHNICIAN',
            'permission_key': 'jobs.parts.reserve',
            'resource_scope': 'GLOBAL',
            'effect': 'ALLOW',
            'description': 'Allow technicians to reserve spare parts',
        },
    )
    assert created.status_code == 201
    rule_id = created.get_json()['data']['rule']['id']

    # Duplicate without upsert -> 409
    dup = client.post(
        '/api/rbac-governance/matrix',
        headers=headers,
        json={
            'role_name': 'TECHNICIAN',
            'permission_key': 'jobs.parts.reserve',
            'resource_scope': 'GLOBAL',
            'effect': 'ALLOW',
        },
    )
    assert dup.status_code == 409

    # Diff preview detects escalation on new ALLOW rule
    diff = client.post(
        '/api/rbac-governance/matrix/diff',
        headers=headers,
        json={
            'proposed_rules': [
                {
                    'role_name': 'TECHNICIAN',
                    'permission_key': 'bookings.refund.issue',
                    'resource_scope': 'GLOBAL',
                    'effect': 'ALLOW',
                }
            ]
        },
    )
    assert diff.status_code == 200
    assert diff.get_json()['data']['has_privilege_escalation'] is True

    # Evaluate technician capability -> ALLOWED via ROLE_MATRIX_ALLOW
    ev1 = client.post(
        '/api/rbac-governance/evaluate',
        headers=headers,
        json={'user_id': tech_id, 'permission_key': 'jobs.parts.reserve', 'resource_scope': 'BRANCH:VJA-01'},
    )
    assert ev1.status_code == 200
    assert ev1.get_json()['data']['evaluation']['allowed'] is True

    # Explicit scoped user DENY overrides role ALLOW for BRANCH:VJA-01
    deny_grant = client.post(
        '/api/rbac-governance/grants',
        headers=headers,
        json={
            'user_id': tech_id,
            'permission_key': 'jobs.parts.reserve',
            'resource_scope': 'BRANCH:VJA-01',
            'effect': 'DENY',
            'elevation_mode': 'PERMANENT',
            'reason': 'Temporary branch restriction pending inventory audit',
        },
    )
    assert deny_grant.status_code == 201
    grant_id = deny_grant.get_json()['data']['grant']['id']

    ev2 = client.post(
        '/api/rbac-governance/evaluate',
        headers=headers,
        json={'user_id': tech_id, 'permission_key': 'jobs.parts.reserve', 'resource_scope': 'BRANCH:VJA-01'},
    )
    assert ev2.status_code == 200
    assert ev2.get_json()['data']['evaluation']['allowed'] is False
    assert ev2.get_json()['data']['evaluation']['reason_code'] == 'EXPLICIT_USER_DENY'

    # Revoke grant restores role allowance
    rev = client.post(
        f'/api/rbac-governance/grants/{grant_id}/revoke',
        headers=headers,
        json={'reason': 'Inventory audit cleared'},
    )
    assert rev.status_code == 200
    assert rev.get_json()['data']['grant']['revoked'] is True

    caps = client.get(f'/api/rbac-governance/users/{tech_id}/capabilities', headers=headers)
    assert caps.status_code == 200
    assert caps.get_json()['data']['capabilities'][0]['allowed'] is True

    # Delete matrix rule
    deleted = client.delete(f'/api/rbac-governance/matrix/{rule_id}', headers=headers)
    assert deleted.status_code == 200


def test_maker_checker_dual_control_self_approval_quorum_and_audit_chain(rg_app):
    with rg_app.app_context():
        _, tech_id, maker_id, checker1_id, checker2_id = _seed_users()

    client = rg_app.test_client()
    maker_h = {'X-User-Id': str(maker_id)}
    chk1_h = {'X-User-Id': str(checker1_id)}
    chk2_h = {'X-User-Id': str(checker2_id)}

    # Initiate CRITICAL grant elevation requiring 2 distinct checkers
    mc_resp = client.post(
        '/api/rbac-governance/maker-checker/requests',
        headers=maker_h,
        json={
            'action_type': 'GRANT_ELEVATION',
            'target_user_id': tech_id,
            'permission_key': 'escrow.vault.release',
            'resource_scope': 'BRANCH:VJA-01',
            'justification': 'Emergency settlement handover for branch lead',
            'payload': {'user_id': tech_id, 'elevation_mode': 'TIME_BOUNDED', 'ttl_minutes': 90},
        },
    )
    assert mc_resp.status_code == 201
    mc_req = mc_resp.get_json()['data']['request']
    assert mc_req['risk_tier'] == 'CRITICAL'
    assert mc_req['required_quorum'] == 2
    req_id = mc_req['id']

    # Maker cannot self-approve (403)
    self_try = client.post(
        f'/api/rbac-governance/maker-checker/requests/{req_id}/decide',
        headers=maker_h,
        json={'decision': 'APPROVE'},
    )
    assert self_try.status_code == 403

    # First distinct checker -> PARTIALLY_APPROVED
    first_ok = client.post(
        f'/api/rbac-governance/maker-checker/requests/{req_id}/decide',
        headers=chk1_h,
        json={'decision': 'APPROVE', 'decision_notes': 'Verified branch escalation ticket'},
    )
    assert first_ok.status_code == 200
    assert first_ok.get_json()['data']['request']['status'] == 'PARTIALLY_APPROVED'
    assert first_ok.get_json()['data']['request']['approvals_count'] == 1

    # Same checker cannot vote twice (409)
    dup_chk = client.post(
        f'/api/rbac-governance/maker-checker/requests/{req_id}/decide',
        headers=chk1_h,
        json={'decision': 'APPROVE'},
    )
    assert dup_chk.status_code == 409

    # Second distinct checker -> EXECUTED & auto-creates time-bounded UserScopedGrant
    second_ok = client.post(
        f'/api/rbac-governance/maker-checker/requests/{req_id}/decide',
        headers=chk2_h,
        json={'decision': 'APPROVE', 'decision_notes': 'Second approval confirmed'},
    )
    assert second_ok.status_code == 200
    body = second_ok.get_json()['data']
    assert body['request']['status'] == 'EXECUTED'
    assert body['executed_artifact']['permission_key'] == 'escrow.vault.release'
    assert body['executed_artifact']['maker_checker_request_id'] == req_id

    # Target user now evaluates ALLOWED for escrow.vault.release in BRANCH:VJA-01
    ev = client.post(
        '/api/rbac-governance/evaluate',
        headers=chk1_h,
        json={
            'user_id': tech_id,
            'permission_key': 'escrow.vault.release',
            'resource_scope': 'BRANCH:VJA-01',
        },
    )
    assert ev.status_code == 200
    assert ev.get_json()['data']['evaluation']['allowed'] is True

    # Verify cryptographic audit trail chain integrity
    chain = client.get('/api/rbac-governance/audits/verify-chain', headers=chk1_h)
    assert chain.status_code == 200
    chain_data = chain.get_json()['data']
    assert chain_data['chain_valid'] is True
    assert chain_data['total_records'] >= 4
