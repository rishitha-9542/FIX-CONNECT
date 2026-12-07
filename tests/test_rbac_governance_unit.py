"""
Unit tests for Fine-Grained RBAC Governance Validators & Policy Engine
(permission key syntax, resource scope, expiry validation, self-approval prevention,
risk classification, wildcard/scope specificity, explicit DENY precedence, quorum, and diffing).
"""

from datetime import datetime, timedelta, timezone
import pytest

from backend.domains.rbac_governance import policy_engine
from backend.domains.rbac_governance.validators import (
    RbacConflictError,
    RbacForbiddenError,
    RbacValidationError,
    prevent_duplicate_checker,
    prevent_self_approval,
    validate_expiry_window,
    validate_permission_key,
    validate_resource_scope,
)


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def test_permission_key_and_resource_scope_validation():
    assert validate_permission_key('Bookings.Refund.Issue') == 'bookings.refund.issue'
    assert validate_permission_key('finance.payout.*', allow_wildcard=True) == 'finance.payout.*'

    with pytest.raises(RbacValidationError):
        validate_permission_key('bookings', allow_wildcard=True)
    with pytest.raises(RbacValidationError):
        validate_permission_key('bookings.refund.*', allow_wildcard=False)
    with pytest.raises(RbacValidationError):
        validate_permission_key('bookings..issue')

    assert validate_resource_scope(None) == 'GLOBAL'
    assert validate_resource_scope('global') == 'GLOBAL'
    assert validate_resource_scope('branch:VJA-01') == 'BRANCH:VJA-01'

    with pytest.raises(RbacValidationError):
        validate_resource_scope('VJA-01')


def test_expiry_window_validation_for_time_bounded_and_breakglass():
    now = _utcnow()
    starts, ends = validate_expiry_window('TIME_BOUNDED', ttl_minutes=90, now=now)
    assert ends == starts + timedelta(minutes=90)

    with pytest.raises(RbacValidationError):
        validate_expiry_window('TIME_BOUNDED', now=now)

    with pytest.raises(RbacValidationError):
        validate_expiry_window('EMERGENCY_BREAKGLASS', ttl_minutes=25 * 60, now=now)

    with pytest.raises(RbacValidationError):
        validate_expiry_window(
            'TIME_BOUNDED',
            expires_at=(now - timedelta(minutes=5)).isoformat(),
            now=now,
        )


def test_maker_checker_self_approval_and_duplicate_checker_guards():
    with pytest.raises(RbacForbiddenError):
        prevent_self_approval(maker_user_id=10, checker_user_id=10)

    prevent_self_approval(maker_user_id=10, checker_user_id=11)

    with pytest.raises(RbacConflictError):
        prevent_duplicate_checker([11, 12], checker_user_id=11)

    prevent_duplicate_checker([11, 12], checker_user_id=13)


def test_classify_action_risk_tiers_and_quorum():
    crit = policy_engine.classify_action_risk('escrow.vault.release')
    assert crit['risk_tier'] == 'CRITICAL'
    assert crit['requires_maker_checker'] is True
    assert crit['recommended_quorum'] == 2

    # Critical baseline cannot be downgraded by explicit LOW tier
    crit_locked = policy_engine.classify_action_risk('rbac.matrix.write', explicit_risk_tier='LOW')
    assert crit_locked['risk_tier'] == 'CRITICAL'

    high = policy_engine.classify_action_risk('bookings.refund.issue')
    assert high['risk_tier'] == 'HIGH'
    assert high['requires_maker_checker'] is True
    assert high['recommended_quorum'] == 1

    low = policy_engine.classify_action_risk('bookings.status.view')
    assert low['risk_tier'] == 'LOW'
    assert low['requires_maker_checker'] is False


def test_resolve_effective_permission_precedence_and_time_bounds():
    now = _utcnow()
    role_rules = [
        {
            'rule_ref': 'RMX-1',
            'role_name': 'ADMIN',
            'permission_key': 'bookings.refund.*',
            'resource_scope': 'GLOBAL',
            'effect': 'ALLOW',
            'risk_tier': 'HIGH',
            'requires_maker_checker': True,
            'min_checker_quorum': 1,
            'active': True,
        },
        {
            'rule_ref': 'RMX-2',
            'role_name': 'ADMIN',
            'permission_key': 'bookings.status.view',
            'resource_scope': 'GLOBAL',
            'effect': 'ALLOW',
            'risk_tier': 'LOW',
            'requires_maker_checker': False,
            'min_checker_quorum': 1,
            'active': True,
        },
    ]

    # Role ALLOW without maker-checker approval yields CHALLENGE_REQUIRED
    challenge = policy_engine.resolve_effective_permission(
        role_name='ADMIN',
        permission_key='bookings.refund.issue',
        resource_scope='BRANCH:VJA-01',
        role_rules=role_rules,
        user_grants=[],
        now=now,
        has_approved_maker_checker=False,
    )
    assert challenge['allowed'] is False
    assert challenge['decision'] == 'CHALLENGE_REQUIRED'
    assert challenge['maker_checker_required'] is True

    # With maker-checker approval token -> ALLOWED
    approved = policy_engine.resolve_effective_permission(
        role_name='ADMIN',
        permission_key='bookings.refund.issue',
        resource_scope='BRANCH:VJA-01',
        role_rules=role_rules,
        user_grants=[],
        now=now,
        has_approved_maker_checker=True,
    )
    assert approved['allowed'] is True
    assert approved['decision'] == 'ALLOWED'

    # Explicit user DENY overrides role ALLOW and user ALLOW
    grants = [
        {
            'grant_ref': 'GRT-ALLOW',
            'permission_key': 'bookings.status.view',
            'resource_scope': 'GLOBAL',
            'effect': 'ALLOW',
            'elevation_mode': 'TIME_BOUNDED',
            'starts_at': now - timedelta(minutes=10),
            'expires_at': now + timedelta(minutes=30),
            'revoked': False,
        },
        {
            'grant_ref': 'GRT-DENY',
            'permission_key': 'bookings.status.view',
            'resource_scope': 'BRANCH:VJA-01',
            'effect': 'DENY',
            'elevation_mode': 'PERMANENT',
            'starts_at': now - timedelta(minutes=10),
            'expires_at': None,
            'revoked': False,
        },
    ]
    denied = policy_engine.resolve_effective_permission(
        role_name='ADMIN',
        permission_key='bookings.status.view',
        resource_scope='BRANCH:VJA-01',
        role_rules=role_rules,
        user_grants=grants,
        now=now,
    )
    assert denied['allowed'] is False
    assert denied['reason_code'] == 'EXPLICIT_USER_DENY'

    # Expired user grant is ignored -> falls back to implicit default DENY for technician
    expired_grant = [
        {
            'grant_ref': 'GRT-EXP',
            'permission_key': 'finance.ledger.read',
            'resource_scope': 'GLOBAL',
            'effect': 'ALLOW',
            'elevation_mode': 'TIME_BOUNDED',
            'starts_at': now - timedelta(hours=2),
            'expires_at': now - timedelta(minutes=1),
            'revoked': False,
        }
    ]
    expired_res = policy_engine.resolve_effective_permission(
        role_name='TECHNICIAN',
        permission_key='finance.ledger.read',
        resource_scope='GLOBAL',
        role_rules=role_rules,
        user_grants=expired_grant,
        now=now,
    )
    assert expired_res['allowed'] is False
    assert expired_res['reason_code'] == 'IMPLICIT_DEFAULT_DENY'


def test_check_quorum_and_policy_diff_escalation_detection():
    q1 = policy_engine.check_quorum([10, 11, 11], required_quorum=2, maker_user_id=10)
    assert q1['approvals_count'] == 1
    assert q1['quorum_met'] is False
    assert q1['remaining_approvals'] == 1

    q2 = policy_engine.check_quorum([11, 12], required_quorum=2, maker_user_id=10)
    assert q2['approvals_count'] == 2
    assert q2['quorum_met'] is True

    before = [
        {
            'role_name': 'OPS_ADMIN',
            'permission_key': 'bookings.refund.issue',
            'resource_scope': 'GLOBAL',
            'effect': 'DENY',
            'risk_tier': 'HIGH',
            'requires_maker_checker': True,
            'min_checker_quorum': 2,
            'active': True,
        }
    ]
    after = [
        {
            'role_name': 'OPS_ADMIN',
            'permission_key': 'bookings.refund.issue',
            'resource_scope': 'GLOBAL',
            'effect': 'ALLOW',
            'risk_tier': 'HIGH',
            'requires_maker_checker': False,
            'min_checker_quorum': 1,
            'active': True,
        }
    ]
    diff = policy_engine.evaluate_policy_diff(before, after)
    assert diff['modified_count'] == 1
    assert diff['has_privilege_escalation'] is True
    reasons = {item['reason'] for item in diff['escalations']}
    assert {'DENY_FLIPPED_TO_ALLOW', 'MAKER_CHECKER_BYPASSED', 'QUORUM_REDUCED'}.issubset(reasons)
