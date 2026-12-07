"""
FIXCONNECT - RBAC Matrix & Maker-Checker Governance Validators and Exceptions
"""

from datetime import datetime, timedelta, timezone
import re
from typing import Any

from backend.domains.rbac_governance.models import (
    EFFECTS,
    ELEVATION_MODES,
    MC_ACTION_TYPES,
    RISK_TIERS,
    ROLE_NAMES,
)

# Dotted permission key: 2 to 4 lowercase segments, optional trailing wildcard segment '*'
# Examples: "bookings.refund.issue", "escrow.vault.release", "finance.payout.*", "rbac.matrix.write"
PERMISSION_KEY_RE = re.compile(r'^[a-z][a-z0-9_]{1,31}(?:\.[a-z][a-z0-9_]{0,31}){0,2}(?:\.(?:[a-z][a-z0-9_]{0,31}|\*))?$')
SCOPE_QUALIFIED_RE = re.compile(r'^[A-Z][A-Z0-9_]{1,23}:[A-Za-z0-9_.-]{1,48}$')
REF_RE = re.compile(r'^[A-Za-z0-9_-]{4,64}$')

MAX_TIME_BOUNDED_HOURS = 24 * 90  # 90 days
MAX_BREAKGLASS_HOURS = 24         # 24 hours
MAX_QUORUM = 5


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class RbacGovernanceError(Exception):
    """Base exception for RBAC Governance domain."""
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class RbacValidationError(RbacGovernanceError):
    status_code = 400


class RbacForbiddenError(RbacGovernanceError):
    status_code = 403


class RbacNotFoundError(RbacGovernanceError):
    status_code = 404


class RbacConflictError(RbacGovernanceError):
    status_code = 409


def validate_enum(value: Any, allowed: tuple[str, ...], field: str, default: str | None = None) -> str:
    if value is None or str(value).strip() == '':
        if default is not None:
            return default
        raise RbacValidationError(f"{field} is required.")
    norm = str(value).strip().upper()
    if norm not in allowed:
        raise RbacValidationError(f"Invalid {field} '{value}'. Allowed: {', '.join(allowed)}.")
    return norm


def parse_int(
    value: Any,
    field: str,
    min_val: int = 0,
    max_val: int | None = None,
    default: int | None = None,
) -> int:
    if value is None or (isinstance(value, str) and value.strip() == ''):
        if default is not None:
            return default
        raise RbacValidationError(f"{field} is required.")
    if isinstance(value, bool):
        raise RbacValidationError(f"{field} must be an integer.")
    try:
        if isinstance(value, float) and not value.is_integer():
            raise ValueError('non-integer float')
        num = int(str(value).strip())
    except (ValueError, TypeError) as exc:
        raise RbacValidationError(f"{field} must be an integer.") from exc

    if num < min_val:
        raise RbacValidationError(f"{field} must be >= {min_val}.")
    if max_val is not None and num > max_val:
        raise RbacValidationError(f"{field} must be <= {max_val}.")
    return num


def parse_bool(value: Any, field: str, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        norm = value.strip().lower()
        if norm in {'true', '1', 'yes'}:
            return True
        if norm in {'false', '0', 'no'}:
            return False
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    raise RbacValidationError(f"{field} must be a boolean.")


def validate_permission_key(value: Any, allow_wildcard: bool = True, field: str = 'permission_key') -> str:
    if value is None or str(value).strip() == '':
        raise RbacValidationError(f"{field} is required.")
    cleaned = str(value).strip().lower()
    if len(cleaned) > 120:
        raise RbacValidationError(f"{field} exceeds maximum length of 120 characters.")
    if '.' not in cleaned:
        raise RbacValidationError(
            f"{field} '{value}' must be dot-namespaced (e.g. 'bookings.refund.issue')."
        )
    if not PERMISSION_KEY_RE.match(cleaned):
        raise RbacValidationError(
            f"{field} '{value}' has invalid syntax. Use 2-4 lowercase segments (e.g. 'domain.resource.action')."
        )
    if not allow_wildcard and '*' in cleaned:
        raise RbacValidationError(f"{field} cannot contain wildcards during capability evaluation.")
    return cleaned


def validate_resource_scope(value: Any, field: str = 'resource_scope') -> str:
    if value is None or str(value).strip() == '':
        return 'GLOBAL'
    cleaned = str(value).strip()
    if cleaned.upper() == 'GLOBAL':
        return 'GLOBAL'
    if len(cleaned) > 80:
        raise RbacValidationError(f"{field} exceeds maximum length of 80 characters.")
    if ':' not in cleaned:
        raise RbacValidationError(
            f"{field} must be 'GLOBAL' or '<SCOPE_TYPE>:<SCOPE_ID>' (e.g. 'BRANCH:VJA-01')."
        )
    prefix, rest = cleaned.split(':', 1)
    normalized = f"{prefix.upper()}:{rest}"
    if not SCOPE_QUALIFIED_RE.match(normalized):
        raise RbacValidationError(
            f"{field} '{value}' has invalid scope format. Expected 'GLOBAL' or 'TYPE:IDENTIFIER'."
        )
    return normalized


def validate_optional_ref(value: Any, field: str = 'ref') -> str | None:
    if value is None or str(value).strip() == '':
        return None
    cleaned = str(value).strip().upper()
    if not REF_RE.match(cleaned):
        raise RbacValidationError(f"{field} must be 4-64 alphanumeric/hyphen/underscore characters.")
    return cleaned


def parse_iso_datetime(value: Any, field: str) -> datetime:
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str) and value.strip():
        raw = value.strip()
        if raw.endswith('Z'):
            raw = raw[:-1] + '+00:00'
        try:
            dt = datetime.fromisoformat(raw)
        except ValueError as exc:
            raise RbacValidationError(f"{field} must be a valid ISO-8601 datetime.") from exc
    else:
        raise RbacValidationError(f"{field} must be a valid ISO-8601 datetime.")

    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def validate_expiry_window(
    elevation_mode: str,
    starts_at: Any = None,
    expires_at: Any = None,
    ttl_minutes: Any = None,
    now: datetime | None = None,
) -> tuple[datetime, datetime | None]:
    ref_now = now or _utcnow()
    start_dt = parse_iso_datetime(starts_at, 'starts_at') if starts_at else ref_now

    end_dt: datetime | None = None
    if expires_at is not None and str(expires_at).strip() != '':
        end_dt = parse_iso_datetime(expires_at, 'expires_at')
    elif ttl_minutes is not None and str(ttl_minutes).strip() != '':
        ttl = parse_int(ttl_minutes, 'ttl_minutes', min_val=1, max_val=MAX_TIME_BOUNDED_HOURS * 60)
        end_dt = start_dt + timedelta(minutes=ttl)

    if elevation_mode in ('TIME_BOUNDED', 'EMERGENCY_BREAKGLASS'):
        if end_dt is None:
            raise RbacValidationError(
                f"{elevation_mode} grant requires either expires_at or ttl_minutes."
            )
        if end_dt <= start_dt:
            raise RbacValidationError("expires_at must be strictly after starts_at.")
        if end_dt <= ref_now:
            raise RbacValidationError("expires_at must be in the future.")

        max_hours = MAX_BREAKGLASS_HOURS if elevation_mode == 'EMERGENCY_BREAKGLASS' else MAX_TIME_BOUNDED_HOURS
        if (end_dt - start_dt) > timedelta(hours=max_hours):
            raise RbacValidationError(
                f"{elevation_mode} duration cannot exceed {max_hours} hours."
            )
    elif end_dt is not None and end_dt <= start_dt:
        raise RbacValidationError("expires_at must be strictly after starts_at.")

    return start_dt, end_dt


def prevent_self_approval(maker_user_id: int, checker_user_id: int) -> None:
    """Enforces strict dual-control separation of duties."""
    if int(maker_user_id) == int(checker_user_id):
        raise RbacForbiddenError(
            "Maker-checker separation of duties violation: the maker cannot approve or reject their own request."
        )


def prevent_duplicate_checker(approver_ids: list[int], checker_user_id: int) -> None:
    if int(checker_user_id) in {int(uid) for uid in (approver_ids or [])}:
        raise RbacConflictError(
            f"Checker user #{checker_user_id} has already recorded an approval on this request."
        )


def validate_matrix_rule_payload(payload: dict, partial: bool = False) -> dict:
    if not isinstance(payload, dict):
        raise RbacValidationError("JSON object payload is required.")

    cleaned: dict[str, Any] = {}
    if not partial or 'role_name' in payload:
        cleaned['role_name'] = validate_enum(payload.get('role_name'), ROLE_NAMES, 'role_name')
    if not partial or 'permission_key' in payload:
        cleaned['permission_key'] = validate_permission_key(payload.get('permission_key'), allow_wildcard=True)
    if not partial or 'resource_scope' in payload:
        cleaned['resource_scope'] = validate_resource_scope(payload.get('resource_scope'))
    if not partial or 'effect' in payload:
        cleaned['effect'] = validate_enum(payload.get('effect'), EFFECTS, 'effect', default='ALLOW')
    if not partial or 'risk_tier' in payload:
        raw_risk = payload.get('risk_tier')
        cleaned['risk_tier'] = (
            validate_enum(raw_risk, RISK_TIERS, 'risk_tier')
            if raw_risk is not None and str(raw_risk).strip() != ''
            else None
        )
    if not partial or 'requires_maker_checker' in payload:
        if 'requires_maker_checker' in payload:
            cleaned['requires_maker_checker'] = parse_bool(
                payload.get('requires_maker_checker'),
                'requires_maker_checker',
            )
    if not partial or 'min_checker_quorum' in payload:
        if 'min_checker_quorum' in payload:
            cleaned['min_checker_quorum'] = parse_int(
                payload.get('min_checker_quorum'),
                'min_checker_quorum',
                min_val=1,
                max_val=MAX_QUORUM,
            )
    if 'description' in payload:
        desc = payload.get('description')
        cleaned['description'] = str(desc).strip()[:255] if desc is not None else None
    if 'active' in payload:
        cleaned['active'] = parse_bool(payload.get('active'), 'active', default=True)
    if 'rule_ref' in payload:
        cleaned['rule_ref'] = validate_optional_ref(payload.get('rule_ref'), 'rule_ref')
    if 'upsert' in payload:
        cleaned['upsert'] = parse_bool(payload.get('upsert'), 'upsert', default=False)

    return cleaned


def validate_user_grant_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise RbacValidationError("JSON object payload is required.")

    user_id = parse_int(payload.get('user_id'), 'user_id', min_val=1)
    permission_key = validate_permission_key(payload.get('permission_key'), allow_wildcard=True)
    resource_scope = validate_resource_scope(payload.get('resource_scope'))
    effect = validate_enum(payload.get('effect'), EFFECTS, 'effect', default='ALLOW')
    elevation_mode = validate_enum(
        payload.get('elevation_mode'),
        ELEVATION_MODES,
        'elevation_mode',
        default='TIME_BOUNDED' if (payload.get('expires_at') or payload.get('ttl_minutes')) else 'PERMANENT',
    )
    reason = str(payload.get('reason') or '').strip()
    if len(reason) < 4:
        raise RbacValidationError("reason is required (at least 4 characters).")

    starts_at, expires_at = validate_expiry_window(
        elevation_mode=elevation_mode,
        starts_at=payload.get('starts_at'),
        expires_at=payload.get('expires_at'),
        ttl_minutes=payload.get('ttl_minutes'),
    )

    return {
        'grant_ref': validate_optional_ref(payload.get('grant_ref'), 'grant_ref'),
        'user_id': user_id,
        'permission_key': permission_key,
        'resource_scope': resource_scope,
        'effect': effect,
        'elevation_mode': elevation_mode,
        'reason': reason[:255],
        'starts_at': starts_at,
        'expires_at': expires_at,
    }


def validate_maker_checker_create_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise RbacValidationError("JSON object payload is required.")

    action_type = validate_enum(payload.get('action_type'), MC_ACTION_TYPES, 'action_type')
    permission_key = validate_permission_key(payload.get('permission_key'), allow_wildcard=True)
    resource_scope = validate_resource_scope(payload.get('resource_scope'))

    raw_risk = payload.get('risk_tier')
    risk_tier = (
        validate_enum(raw_risk, RISK_TIERS, 'risk_tier')
        if raw_risk is not None and str(raw_risk).strip() != ''
        else None
    )

    target_user_id = (
        parse_int(payload.get('target_user_id'), 'target_user_id', min_val=1)
        if payload.get('target_user_id') is not None and str(payload.get('target_user_id')).strip() != ''
        else None
    )

    required_quorum = (
        parse_int(payload.get('required_quorum'), 'required_quorum', min_val=1, max_val=MAX_QUORUM)
        if payload.get('required_quorum') is not None and str(payload.get('required_quorum')).strip() != ''
        else None
    )

    sla_hours = (
        parse_int(payload.get('sla_hours'), 'sla_hours', min_val=1, max_val=168)
        if payload.get('sla_hours') is not None and str(payload.get('sla_hours')).strip() != ''
        else None
    )

    justification = str(payload.get('justification') or '').strip()
    if len(justification) < 6:
        raise RbacValidationError("justification is required (at least 6 characters).")

    action_payload = payload.get('payload')
    if action_payload is None:
        action_payload = {}
    if not isinstance(action_payload, dict):
        raise RbacValidationError("payload must be a JSON object.")

    return {
        'request_ref': validate_optional_ref(payload.get('request_ref'), 'request_ref'),
        'action_type': action_type,
        'permission_key': permission_key,
        'resource_scope': resource_scope,
        'risk_tier': risk_tier,
        'target_user_id': target_user_id,
        'required_quorum': required_quorum,
        'sla_hours': sla_hours,
        'justification': justification[:500],
        'payload': action_payload,
    }


def validate_maker_checker_decision_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise RbacValidationError("JSON object payload is required.")
    decision = validate_enum(payload.get('decision'), ('APPROVE', 'REJECT'), 'decision')
    notes = str(payload.get('decision_notes') or '').strip()
    if decision == 'REJECT' and len(notes) < 4:
        raise RbacValidationError("decision_notes (min 4 chars) are required when rejecting a request.")
    return {
        'decision': decision,
        'decision_notes': notes[:500] if notes else None,
    }


def validate_evaluate_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise RbacValidationError("JSON object payload is required.")
    user_id = (
        parse_int(payload.get('user_id'), 'user_id', min_val=1)
        if payload.get('user_id') is not None and str(payload.get('user_id')).strip() != ''
        else None
    )
    permission_key = validate_permission_key(payload.get('permission_key'), allow_wildcard=False)
    resource_scope = validate_resource_scope(payload.get('resource_scope'))
    has_approved_mc = parse_bool(payload.get('has_approved_maker_checker'), 'has_approved_maker_checker', default=False)
    return {
        'user_id': user_id,
        'permission_key': permission_key,
        'resource_scope': resource_scope,
        'has_approved_maker_checker': has_approved_mc,
    }
