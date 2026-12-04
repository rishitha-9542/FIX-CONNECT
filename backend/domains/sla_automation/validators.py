"""
FIXCONNECT - SLA Policy Automation Input Validators
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import math
import re
from typing import Any, Dict, Optional

from backend.domains.sla_automation.escalation_engine import (
    SlaAutomationError,
    validate_threshold_ladder,
)
from backend.domains.sla_automation.models import (
    ESCALATION_TARGET_ROLES,
    METRIC_TYPES,
    TARGET_CHANNELS,
    WAIVER_REASON_CODES,
)

RULE_CODE_PATTERN = re.compile(r'^[A-Z0-9][A-Z0-9_-]{2,63}$')
MAX_VOUCHER_INR = Decimal('10000.00')


def _normalize_scope(raw: Any, default: str = 'ALL') -> str:
    cleaned = str(raw if raw is not None else '').strip()
    if not cleaned:
        return default
    if len(cleaned) > 80:
        raise SlaAutomationError("Scope value cannot exceed 80 characters")
    return cleaned.upper() if cleaned.upper() == 'ALL' else cleaned


def _parse_voucher_inr(raw: Any) -> Decimal:
    if raw is None or raw == '':
        return Decimal('0.00')
    try:
        dec = Decimal(str(raw)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError, TypeError):
        raise SlaAutomationError("auto_voucher_inr must be a valid decimal amount")
    if dec < Decimal('0.00') or dec > MAX_VOUCHER_INR:
        raise SlaAutomationError(f"auto_voucher_inr must be between 0.00 and {MAX_VOUCHER_INR}")
    return dec


def _parse_cooldown(raw: Any, default: int = 30) -> int:
    if raw is None or raw == '':
        return default
    try:
        val = int(raw)
    except (TypeError, ValueError):
        raise SlaAutomationError("cooldown_minutes must be an integer")
    if val < 1 or val > 1440:
        raise SlaAutomationError("cooldown_minutes must be between 1 and 1440")
    return val


def validate_rule_create_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise SlaAutomationError("Invalid JSON payload")

    rule_code = str(data.get('rule_code') or '').strip().upper()
    if not RULE_CODE_PATTERN.match(rule_code):
        raise SlaAutomationError(
            "rule_code must be 3-64 characters of uppercase letters, digits, '_' or '-'"
        )

    name = str(data.get('name') or '').strip()
    if len(name) < 3 or len(name) > 140:
        raise SlaAutomationError("name must be between 3 and 140 characters")

    metric_type = str(data.get('metric_type') or '').strip().upper()
    if metric_type not in METRIC_TYPES:
        raise SlaAutomationError(f"metric_type must be one of {METRIC_TYPES}")

    escalation_target_role = str(data.get('escalation_target_role') or '').strip().upper()
    if escalation_target_role not in ESCALATION_TARGET_ROLES:
        raise SlaAutomationError(
            f"escalation_target_role must be one of {ESCALATION_TARGET_ROLES}"
        )

    warn_v, breach_v, crit_v = validate_threshold_ladder(
        data.get('warn_threshold'),
        data.get('breach_threshold'),
        data.get('critical_threshold'),
    )

    city_scope = _normalize_scope(data.get('city_scope'), default='ALL')
    appliance_category_scope = _normalize_scope(
        data.get('appliance_category_scope'),
        default='ALL',
    )
    auto_voucher_inr = _parse_voucher_inr(data.get('auto_voucher_inr', '0.00'))
    cooldown_minutes = _parse_cooldown(data.get('cooldown_minutes'), default=30)
    active = bool(data.get('active', True))

    return {
        'rule_code': rule_code,
        'name': name,
        'metric_type': metric_type,
        'city_scope': city_scope,
        'appliance_category_scope': appliance_category_scope,
        'warn_threshold': warn_v,
        'breach_threshold': breach_v,
        'critical_threshold': crit_v,
        'escalation_target_role': escalation_target_role,
        'auto_voucher_inr': auto_voucher_inr,
        'cooldown_minutes': cooldown_minutes,
        'active': active,
    }


def validate_rule_update_payload(data: Dict[str, Any], existing_rule: Any) -> Dict[str, Any]:
    if not isinstance(data, dict) or not data:
        raise SlaAutomationError("Update payload cannot be empty")

    cleaned: Dict[str, Any] = {}
    if 'name' in data:
        name = str(data.get('name') or '').strip()
        if len(name) < 3 or len(name) > 140:
            raise SlaAutomationError("name must be between 3 and 140 characters")
        cleaned['name'] = name

    if 'metric_type' in data:
        mt = str(data.get('metric_type') or '').strip().upper()
        if mt not in METRIC_TYPES:
            raise SlaAutomationError(f"metric_type must be one of {METRIC_TYPES}")
        cleaned['metric_type'] = mt

    if 'city_scope' in data:
        cleaned['city_scope'] = _normalize_scope(data.get('city_scope'), default='ALL')

    if 'appliance_category_scope' in data:
        cleaned['appliance_category_scope'] = _normalize_scope(
            data.get('appliance_category_scope'),
            default='ALL',
        )

    if 'escalation_target_role' in data:
        role = str(data.get('escalation_target_role') or '').strip().upper()
        if role not in ESCALATION_TARGET_ROLES:
            raise SlaAutomationError(
                f"escalation_target_role must be one of {ESCALATION_TARGET_ROLES}"
            )
        cleaned['escalation_target_role'] = role

    if 'auto_voucher_inr' in data:
        cleaned['auto_voucher_inr'] = _parse_voucher_inr(data.get('auto_voucher_inr'))

    if 'cooldown_minutes' in data:
        cleaned['cooldown_minutes'] = _parse_cooldown(data.get('cooldown_minutes'))

    if 'active' in data:
        if not isinstance(data.get('active'), bool):
            raise SlaAutomationError("active must be a boolean")
        cleaned['active'] = data['active']

    if any(k in data for k in ('warn_threshold', 'breach_threshold', 'critical_threshold')):
        warn_v, breach_v, crit_v = validate_threshold_ladder(
            data.get('warn_threshold', existing_rule.warn_threshold),
            data.get('breach_threshold', existing_rule.breach_threshold),
            data.get('critical_threshold', existing_rule.critical_threshold),
        )
        cleaned['warn_threshold'] = warn_v
        cleaned['breach_threshold'] = breach_v
        cleaned['critical_threshold'] = crit_v

    if not cleaned:
        raise SlaAutomationError("No valid updatable fields provided")
    return cleaned


def validate_evaluate_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise SlaAutomationError("Invalid JSON payload")

    metric_type = str(data.get('metric_type') or '').strip().upper()
    if metric_type not in METRIC_TYPES:
        raise SlaAutomationError(f"metric_type must be one of {METRIC_TYPES}")

    booking_id = str(data.get('booking_id') or '').strip()
    if not booking_id or len(booking_id) > 32:
        raise SlaAutomationError("booking_id is required and must be <= 32 characters")

    try:
        observed_value = float(data.get('observed_value'))
    except (TypeError, ValueError):
        raise SlaAutomationError("observed_value must be a valid number")
    if not math.isfinite(observed_value) or observed_value < 0:
        raise SlaAutomationError("observed_value must be a finite number >= 0")

    technician_id: Optional[int] = None
    if data.get('technician_id') is not None and data.get('technician_id') != '':
        try:
            technician_id = int(data['technician_id'])
        except (TypeError, ValueError):
            raise SlaAutomationError("technician_id must be a positive integer")
        if technician_id <= 0:
            raise SlaAutomationError("technician_id must be a positive integer")

    target_channel: Optional[str] = None
    if data.get('target_channel') is not None and str(data.get('target_channel')).strip():
        target_channel = str(data['target_channel']).strip().upper()
        if target_channel not in TARGET_CHANNELS:
            raise SlaAutomationError(f"target_channel must be one of {TARGET_CHANNELS}")

    city = str(data.get('city') or '').strip() or None
    appliance_category = str(data.get('appliance_category') or '').strip() or None
    rule_code = str(data.get('rule_code') or '').strip().upper() or None

    rule_id: Optional[int] = None
    if data.get('rule_id') is not None and data.get('rule_id') != '':
        try:
            rule_id = int(data['rule_id'])
        except (TypeError, ValueError):
            raise SlaAutomationError("rule_id must be a positive integer")
        if rule_id <= 0:
            raise SlaAutomationError("rule_id must be a positive integer")

    notes = str(data.get('notes') or '').strip() or None

    return {
        'metric_type': metric_type,
        'booking_id': booking_id,
        'technician_id': technician_id,
        'observed_value': observed_value,
        'city': city,
        'appliance_category': appliance_category,
        'rule_id': rule_id,
        'rule_code': rule_code,
        'target_channel': target_channel,
        'notes': notes,
    }


def validate_waiver_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise SlaAutomationError("Invalid JSON payload")

    reason_code = str(data.get('reason_code') or '').strip().upper()
    if reason_code not in WAIVER_REASON_CODES:
        raise SlaAutomationError(f"reason_code must be one of {WAIVER_REASON_CODES}")

    justification = str(data.get('justification') or '').strip()
    if len(justification) < 10 or len(justification) > 1000:
        raise SlaAutomationError("justification must be between 10 and 1000 characters")

    return {
        'reason_code': reason_code,
        'justification': justification,
    }


def validate_rollback_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise SlaAutomationError("Invalid JSON payload")

    raw_reason = data.get('rollback_reason')
    if raw_reason is None or not str(raw_reason).strip():
        reason = "Administrative waiver reversal"
    else:
        reason = str(raw_reason).strip()
        if len(reason) < 5 or len(reason) > 500:
            raise SlaAutomationError("rollback_reason must be between 5 and 500 characters")

    return {'rollback_reason': reason}
