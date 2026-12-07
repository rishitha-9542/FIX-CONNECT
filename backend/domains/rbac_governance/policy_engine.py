"""
FIXCONNECT - Fine-Grained RBAC Policy Evaluation & Risk Classification Engine
Pure deterministic functions for permission matching, scope resolution,
time-bounded grant evaluation, quorum verification, and policy diffing.
"""

from datetime import datetime, timezone
from typing import Any

from backend.domains.rbac_governance.models import RISK_TIERS

RISK_ORDER = {tier: idx for idx, tier in enumerate(RISK_TIERS)}

CRITICAL_PATTERNS = (
    'breakglass',
    'rbac.matrix',
    'escrow.release',
    'escrow.vault.release',
    'payout.batch',
    'audit.purge',
    'user.role.escalate',
    'super_admin',
    'system.key',
)

HIGH_PATTERNS = (
    'refund',
    'writeoff',
    'chargeback',
    'grant.elevate',
    'delete',
    'suspend',
    'block',
    'tax.override',
    'payroll.adjust',
    'royalty.settle',
)

MEDIUM_PATTERNS = (
    'update',
    'edit',
    'approve',
    'export',
    'assign',
    'create',
    'write',
    'revoke',
)

SLA_HOURS_BY_RISK = {
    'CRITICAL': 4,
    'HIGH': 12,
    'MEDIUM': 24,
    'LOW': 48,
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _field(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _parse_dt(val: Any) -> datetime | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.replace(tzinfo=None) if val.tzinfo else val
    if isinstance(val, str) and val.strip():
        raw = val.strip()
        if raw.endswith('Z'):
            raw = raw[:-1] + '+00:00'
        dt = datetime.fromisoformat(raw)
        return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt
    return None


def classify_action_risk(permission_key: str, explicit_risk_tier: str | None = None) -> dict:
    """
    Classifies a permission key into a deterministic risk tier and dual-control policy.
    Explicit tier can elevate risk above the inferred baseline, never silently downgrade
    a CRITICAL action.
    """
    key = (permission_key or '').strip().lower()

    inferred = 'LOW'
    if any(pat in key for pat in CRITICAL_PATTERNS):
        inferred = 'CRITICAL'
    elif any(pat in key for pat in HIGH_PATTERNS):
        inferred = 'HIGH'
    elif any(pat in key for pat in MEDIUM_PATTERNS):
        inferred = 'MEDIUM'

    tier = inferred
    if explicit_risk_tier and explicit_risk_tier in RISK_ORDER:
        if RISK_ORDER[explicit_risk_tier] > RISK_ORDER[inferred]:
            tier = explicit_risk_tier
        elif inferred != 'CRITICAL':
            tier = explicit_risk_tier

    requires_mc = tier in ('HIGH', 'CRITICAL')
    quorum = 2 if tier == 'CRITICAL' else 1
    return {
        'permission_key': key,
        'inferred_risk_tier': inferred,
        'risk_tier': tier,
        'requires_maker_checker': requires_mc,
        'recommended_quorum': quorum,
        'default_sla_hours': SLA_HOURS_BY_RISK[tier],
    }


def permission_match_specificity(pattern: str, requested_key: str) -> int:
    """
    Returns match specificity (> 0 if pattern matches requested_key, 0 otherwise).
    Exact match outranks deep wildcard, which outranks shallow wildcard.
    """
    pat = (pattern or '').strip().lower()
    req = (requested_key or '').strip().lower()
    if not pat or not req:
        return 0
    if pat == req:
        return len(req.split('.')) * 10 + 5

    pat_parts = pat.split('.')
    req_parts = req.split('.')
    if pat_parts[-1] != '*':
        return 0
    prefix = pat_parts[:-1]
    if len(req_parts) < len(prefix):
        return 0
    if req_parts[:len(prefix)] == prefix:
        return len(pat_parts) * 10
    return 0


def scope_match_specificity(rule_scope: str, requested_scope: str) -> int:
    """
    Returns 2 for exact scope match, 1 for GLOBAL fallback, 0 for mismatch.
    """
    r_scope = (rule_scope or 'GLOBAL').strip()
    q_scope = (requested_scope or 'GLOBAL').strip()
    if r_scope.upper() == q_scope.upper():
        return 2
    if r_scope.upper() == 'GLOBAL':
        return 1
    return 0


def is_grant_active(grant: Any, now: datetime | None = None) -> bool:
    ref_now = now or _utcnow()
    if bool(_field(grant, 'revoked', False)):
        return False
    starts_at = _parse_dt(_field(grant, 'starts_at'))
    expires_at = _parse_dt(_field(grant, 'expires_at'))
    if starts_at and starts_at > ref_now:
        return False
    if expires_at and expires_at <= ref_now:
        return False
    return True


def _pick_strongest(matches: list[tuple[int, int, Any]]) -> Any | None:
    if not matches:
        return None
    # Sort by (perm_specificity, scope_specificity) descending
    matches.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return matches[0][2]


def resolve_effective_permission(
    role_name: str,
    permission_key: str,
    resource_scope: str,
    role_rules: list[Any],
    user_grants: list[Any],
    now: datetime | None = None,
    has_approved_maker_checker: bool = False,
) -> dict:
    """
    Resolves effective capability combining:
      1. Explicit User DENY overrides (highest precedence)
      2. Active User ALLOW grants / time-bounded elevations / breakglass
      3. Role Matrix DENY rules
      4. Role Matrix ALLOW rules
      5. Implicit default DENY
    Also enforces maker-checker challenge detection when dual-control is required.
    """
    ref_now = now or _utcnow()
    norm_role = (role_name or '').strip().upper()
    norm_perm = (permission_key or '').strip().lower()
    norm_scope = (resource_scope or 'GLOBAL').strip()

    user_denies: list[tuple[int, int, Any]] = []
    user_allows: list[tuple[int, int, Any]] = []
    for g_obj in (user_grants or []):
        if not is_grant_active(g_obj, now=ref_now):
            continue
        p_spec = permission_match_specificity(_field(g_obj, 'permission_key', ''), norm_perm)
        s_spec = scope_match_specificity(_field(g_obj, 'resource_scope', 'GLOBAL'), norm_scope)
        if p_spec == 0 or s_spec == 0:
            continue
        effect = str(_field(g_obj, 'effect', 'ALLOW')).upper()
        if effect == 'DENY':
            user_denies.append((p_spec, s_spec, g_obj))
        else:
            user_allows.append((p_spec, s_spec, g_obj))

    role_denies: list[tuple[int, int, Any]] = []
    role_allows: list[tuple[int, int, Any]] = []
    for r_obj in (role_rules or []):
        if not bool(_field(r_obj, 'active', True)):
            continue
        if str(_field(r_obj, 'role_name', '')).upper() != norm_role:
            continue
        p_spec = permission_match_specificity(_field(r_obj, 'permission_key', ''), norm_perm)
        s_spec = scope_match_specificity(_field(r_obj, 'resource_scope', 'GLOBAL'), norm_scope)
        if p_spec == 0 or s_spec == 0:
            continue
        effect = str(_field(r_obj, 'effect', 'ALLOW')).upper()
        if effect == 'DENY':
            role_denies.append((p_spec, s_spec, r_obj))
        else:
            role_allows.append((p_spec, s_spec, r_obj))

    classified = classify_action_risk(norm_perm)
    matched_role_rule = _pick_strongest(role_allows) or _pick_strongest(role_denies)
    effective_risk = (
        _field(matched_role_rule, 'risk_tier')
        if matched_role_rule and _field(matched_role_rule, 'risk_tier') in RISK_ORDER
        else classified['risk_tier']
    )
    rule_requires_mc = bool(_field(matched_role_rule, 'requires_maker_checker', False)) if matched_role_rule else False
    quorum_required = int(_field(matched_role_rule, 'min_checker_quorum', 1) or 1) if matched_role_rule else classified['recommended_quorum']

    # 1. Explicit User DENY
    top_user_deny = _pick_strongest(user_denies)
    if top_user_deny is not None:
        return {
            'allowed': False,
            'decision': 'DENIED',
            'reason_code': 'EXPLICIT_USER_DENY',
            'risk_tier': effective_risk,
            'maker_checker_required': False,
            'quorum_required': 0,
            'matched_source': 'USER_GRANT',
            'matched_ref': _field(top_user_deny, 'grant_ref'),
            'role_name': norm_role,
            'permission_key': norm_perm,
            'resource_scope': norm_scope,
        }

    # 2. Active User ALLOW (permanent, time-bounded, or emergency breakglass)
    top_user_allow = _pick_strongest(user_allows)
    if top_user_allow is not None:
        mode = str(_field(top_user_allow, 'elevation_mode', 'PERMANENT')).upper()
        mc_linked = _field(top_user_allow, 'maker_checker_request_id') is not None
        needs_challenge = (
            rule_requires_mc
            and mode != 'EMERGENCY_BREAKGLASS'
            and not mc_linked
            and not has_approved_maker_checker
        )
        if needs_challenge:
            return {
                'allowed': False,
                'decision': 'CHALLENGE_REQUIRED',
                'reason_code': 'MAKER_CHECKER_REQUIRED',
                'risk_tier': effective_risk,
                'maker_checker_required': True,
                'quorum_required': quorum_required,
                'matched_source': 'USER_GRANT',
                'matched_ref': _field(top_user_allow, 'grant_ref'),
                'role_name': norm_role,
                'permission_key': norm_perm,
                'resource_scope': norm_scope,
            }

        reason = (
            'EMERGENCY_BREAKGLASS'
            if mode == 'EMERGENCY_BREAKGLASS'
            else ('TIME_BOUNDED_ELEVATION' if mode == 'TIME_BOUNDED' else 'USER_SCOPED_GRANT')
        )
        return {
            'allowed': True,
            'decision': 'ALLOWED',
            'reason_code': reason,
            'risk_tier': effective_risk,
            'maker_checker_required': rule_requires_mc,
            'quorum_required': quorum_required if rule_requires_mc else 0,
            'matched_source': 'USER_GRANT',
            'matched_ref': _field(top_user_allow, 'grant_ref'),
            'elevation_mode': mode,
            'expires_at': (
                _parse_dt(_field(top_user_allow, 'expires_at')).isoformat()
                if _parse_dt(_field(top_user_allow, 'expires_at'))
                else None
            ),
            'role_name': norm_role,
            'permission_key': norm_perm,
            'resource_scope': norm_scope,
        }

    # 3. Role Matrix DENY
    top_role_deny = _pick_strongest(role_denies)
    if top_role_deny is not None:
        return {
            'allowed': False,
            'decision': 'DENIED',
            'reason_code': 'ROLE_MATRIX_DENY',
            'risk_tier': _field(top_role_deny, 'risk_tier', effective_risk),
            'maker_checker_required': False,
            'quorum_required': 0,
            'matched_source': 'ROLE_MATRIX',
            'matched_ref': _field(top_role_deny, 'rule_ref'),
            'role_name': norm_role,
            'permission_key': norm_perm,
            'resource_scope': norm_scope,
        }

    # 4. Role Matrix ALLOW
    top_role_allow = _pick_strongest(role_allows)
    if top_role_allow is not None:
        r_risk = _field(top_role_allow, 'risk_tier', effective_risk)
        r_mc = bool(_field(top_role_allow, 'requires_maker_checker', False))
        r_quorum = int(_field(top_role_allow, 'min_checker_quorum', 1) or 1)
        if r_mc and not has_approved_maker_checker:
            return {
                'allowed': False,
                'decision': 'CHALLENGE_REQUIRED',
                'reason_code': 'MAKER_CHECKER_REQUIRED',
                'risk_tier': r_risk,
                'maker_checker_required': True,
                'quorum_required': r_quorum,
                'matched_source': 'ROLE_MATRIX',
                'matched_ref': _field(top_role_allow, 'rule_ref'),
                'role_name': norm_role,
                'permission_key': norm_perm,
                'resource_scope': norm_scope,
            }
        return {
            'allowed': True,
            'decision': 'ALLOWED',
            'reason_code': 'ROLE_MATRIX_ALLOW',
            'risk_tier': r_risk,
            'maker_checker_required': r_mc,
            'quorum_required': r_quorum if r_mc else 0,
            'matched_source': 'ROLE_MATRIX',
            'matched_ref': _field(top_role_allow, 'rule_ref'),
            'role_name': norm_role,
            'permission_key': norm_perm,
            'resource_scope': norm_scope,
        }

    # 5. Implicit default DENY
    return {
        'allowed': False,
        'decision': 'DENIED',
        'reason_code': 'IMPLICIT_DEFAULT_DENY',
        'risk_tier': classified['risk_tier'],
        'maker_checker_required': False,
        'quorum_required': 0,
        'matched_source': 'DEFAULT_DENY',
        'matched_ref': None,
        'role_name': norm_role,
        'permission_key': norm_perm,
        'resource_scope': norm_scope,
    }


def check_quorum(approver_ids: list[int], required_quorum: int, maker_user_id: int) -> dict:
    """
    Verifies distinct non-maker checker approvals against required_quorum.
    """
    req_q = max(1, int(required_quorum or 1))
    distinct_valid = []
    seen = set()
    for uid in (approver_ids or []):
        uid_int = int(uid)
        if uid_int == int(maker_user_id) or uid_int in seen:
            continue
        seen.add(uid_int)
        distinct_valid.append(uid_int)

    count = len(distinct_valid)
    return {
        'valid_approver_ids': distinct_valid,
        'approvals_count': count,
        'required_quorum': req_q,
        'quorum_met': count >= req_q,
        'remaining_approvals': max(0, req_q - count),
    }


def evaluate_policy_diff(before_rules: list[dict], after_rules: list[dict]) -> dict:
    """
    Computes structural diff and privilege escalation flags between two policy sets
    keyed by (role_name, permission_key, resource_scope).
    """
    def _key(rule: dict) -> tuple[str, str, str]:
        return (
            str(rule.get('role_name', '')).upper(),
            str(rule.get('permission_key', '')).lower(),
            str(rule.get('resource_scope', 'GLOBAL')).upper(),
        )

    before_map = {_key(r): r for r in (before_rules or [])}
    after_map = {_key(r): r for r in (after_rules or [])}

    added = []
    removed = []
    modified = []
    escalations = []

    for k, a in after_map.items():
        if k not in before_map:
            added.append(a)
            if str(a.get('effect', 'ALLOW')).upper() == 'ALLOW' and bool(a.get('active', True)):
                escalations.append({
                    'key': list(k),
                    'reason': 'NEW_ALLOW_RULE',
                    'risk_tier': a.get('risk_tier', 'LOW'),
                })
        else:
            b = before_map[k]
            changes = {}
            for attr in ('effect', 'risk_tier', 'requires_maker_checker', 'min_checker_quorum', 'active'):
                if b.get(attr) != a.get(attr):
                    changes[attr] = {'before': b.get(attr), 'after': a.get(attr)}
            if changes:
                modified.append({'key': list(k), 'changes': changes})
                if changes.get('effect') == {'before': 'DENY', 'after': 'ALLOW'}:
                    escalations.append({'key': list(k), 'reason': 'DENY_FLIPPED_TO_ALLOW'})
                if changes.get('requires_maker_checker') == {'before': True, 'after': False}:
                    escalations.append({'key': list(k), 'reason': 'MAKER_CHECKER_BYPASSED'})
                if (
                    'min_checker_quorum' in changes
                    and int(a.get('min_checker_quorum', 1)) < int(b.get('min_checker_quorum', 1))
                ):
                    escalations.append({'key': list(k), 'reason': 'QUORUM_REDUCED'})

    for k, b in before_map.items():
        if k not in after_map:
            removed.append(b)

    return {
        'added_count': len(added),
        'removed_count': len(removed),
        'modified_count': len(modified),
        'escalation_count': len(escalations),
        'has_privilege_escalation': len(escalations) > 0,
        'added': added,
        'removed': removed,
        'modified': modified,
        'escalations': escalations,
    }
