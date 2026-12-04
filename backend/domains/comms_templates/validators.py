"""
FIXCONNECT - Communications Templates Input Validators
"""

import re
from typing import Any, Dict, List, Optional

from backend.domains.comms_templates.models import (
    CHANNELS,
    EVENT_TRIGGERS,
    LANGUAGES,
    VARIANT_LABELS,
)
from backend.domains.comms_templates.template_engine import (
    CommsTemplateError,
    VAR_NAME_PATTERN,
    extract_placeholders,
    validate_dlt_template_id,
)

TEMPLATE_CODE_PATTERN = re.compile(r'^[A-Z0-9][A-Z0-9_-]{2,63}$')
ALLOWED_SIMULATE_OUTCOMES = ('DELIVERED', 'BOUNCED', 'DISPATCHED')


def _normalize_required_vars(raw_vars: Any) -> List[str]:
    if raw_vars is None:
        return []
    if not isinstance(raw_vars, list):
        raise CommsTemplateError("required_vars must be a list of variable names")
    cleaned: List[str] = []
    for item in raw_vars:
        name = str(item or '').strip()
        if not VAR_NAME_PATTERN.match(name):
            raise CommsTemplateError(
                f"Invalid variable name '{name}'; must match [a-zA-Z_][a-zA-Z0-9_]*"
            )
        if name not in cleaned:
            cleaned.append(name)
    return cleaned


def validate_template_create_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise CommsTemplateError("Invalid JSON payload")

    template_code = str(data.get('template_code') or '').strip().upper()
    if not TEMPLATE_CODE_PATTERN.match(template_code):
        raise CommsTemplateError(
            "template_code must be 3-64 characters of uppercase letters, digits, '_' or '-'"
        )

    name = str(data.get('name') or '').strip()
    if len(name) < 3 or len(name) > 140:
        raise CommsTemplateError("name must be between 3 and 140 characters")

    channel = str(data.get('channel') or '').strip().upper()
    if channel not in CHANNELS:
        raise CommsTemplateError(f"channel must be one of {CHANNELS}")

    event_trigger = str(data.get('event_trigger') or '').strip().upper()
    if event_trigger not in EVENT_TRIGGERS:
        raise CommsTemplateError(f"event_trigger must be one of {EVENT_TRIGGERS}")

    dlt_template_id = validate_dlt_template_id(channel, data.get('dlt_template_id'))
    required_vars = _normalize_required_vars(data.get('required_vars'))

    return {
        'template_code': template_code,
        'name': name,
        'channel': channel,
        'event_trigger': event_trigger,
        'dlt_template_id': dlt_template_id,
        'required_vars': required_vars,
    }


def validate_template_update_payload(
    data: Dict[str, Any],
    existing_channel: str,
    existing_dlt_id: Optional[str],
) -> Dict[str, Any]:
    if not isinstance(data, dict) or not data:
        raise CommsTemplateError("Update payload cannot be empty")

    cleaned: Dict[str, Any] = {}
    if 'name' in data:
        name = str(data.get('name') or '').strip()
        if len(name) < 3 or len(name) > 140:
            raise CommsTemplateError("name must be between 3 and 140 characters")
        cleaned['name'] = name

    if 'event_trigger' in data:
        event_trigger = str(data.get('event_trigger') or '').strip().upper()
        if event_trigger not in EVENT_TRIGGERS:
            raise CommsTemplateError(f"event_trigger must be one of {EVENT_TRIGGERS}")
        cleaned['event_trigger'] = event_trigger

    if 'dlt_template_id' in data:
        cleaned['dlt_template_id'] = validate_dlt_template_id(
            existing_channel,
            data.get('dlt_template_id'),
        )
    elif existing_channel == 'SMS':
        validate_dlt_template_id(existing_channel, existing_dlt_id)

    if 'required_vars' in data:
        cleaned['required_vars'] = _normalize_required_vars(data.get('required_vars'))

    if not cleaned:
        raise CommsTemplateError("No valid updatable fields provided")
    return cleaned


def validate_variant_payload(data: Dict[str, Any], channel: str) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise CommsTemplateError("Invalid JSON payload")

    language = str(data.get('language') or 'en').strip().lower()
    if language not in LANGUAGES:
        raise CommsTemplateError(f"language must be one of {LANGUAGES}")

    variant_label = str(data.get('variant_label') or 'CONTROL_A').strip().upper()
    if variant_label not in VARIANT_LABELS:
        raise CommsTemplateError(f"variant_label must be one of {VARIANT_LABELS}")

    body_text = str(data.get('body_text') or '').strip()
    if not body_text:
        raise CommsTemplateError("body_text is required")
    body_placeholders = extract_placeholders(body_text)

    raw_subject = data.get('subject_line')
    subject_line: Optional[str] = None
    subject_placeholders: List[str] = []
    if raw_subject is not None and str(raw_subject).strip():
        subject_line = str(raw_subject).strip()
        if len(subject_line) > 200:
            raise CommsTemplateError("subject_line cannot exceed 200 characters")
        subject_placeholders = extract_placeholders(subject_line)
    elif channel == 'EMAIL':
        raise CommsTemplateError("subject_line is required for EMAIL templates")

    try:
        weight = int(data.get('traffic_weight_pct', 100))
    except (TypeError, ValueError):
        raise CommsTemplateError("traffic_weight_pct must be an integer between 1 and 100")
    if weight < 1 or weight > 100:
        raise CommsTemplateError("traffic_weight_pct must be between 1 and 100")

    version_num = None
    if data.get('version_num') is not None:
        try:
            version_num = int(data['version_num'])
        except (TypeError, ValueError):
            raise CommsTemplateError("version_num must be a positive integer")
        if version_num < 1:
            raise CommsTemplateError("version_num must be >= 1")

    extracted = body_placeholders + [p for p in subject_placeholders if p not in body_placeholders]

    return {
        'language': language,
        'variant_label': variant_label,
        'body_text': body_text,
        'subject_line': subject_line,
        'traffic_weight_pct': weight,
        'version_num': version_num,
        'bump_version': bool(data.get('bump_version', False)),
        'deactivate_prior': bool(data.get('deactivate_prior', True)),
        'extracted_placeholders': extracted,
    }


def validate_render_payload(data: Dict[str, Any], require_recipient: bool = False) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise CommsTemplateError("Invalid JSON payload")

    language = str(data.get('language') or 'en').strip().lower()
    if language not in LANGUAGES:
        raise CommsTemplateError(f"language must be one of {LANGUAGES}")

    variant_label = data.get('variant_label')
    if variant_label is not None and str(variant_label).strip():
        variant_label = str(variant_label).strip().upper()
        if variant_label not in VARIANT_LABELS:
            raise CommsTemplateError(f"variant_label must be one of {VARIANT_LABELS}")
    else:
        variant_label = None

    variables = data.get('variables')
    if variables is None:
        variables = {}
    if not isinstance(variables, dict):
        raise CommsTemplateError("variables must be a JSON object")

    recipient = str(data.get('recipient') or '').strip()
    if require_recipient and not recipient:
        raise CommsTemplateError("recipient is required for dispatch simulation")

    dispatch_seed = str(data.get('dispatch_seed') or recipient or 'preview-seed').strip()

    simulate_outcome = str(data.get('simulate_outcome') or 'DELIVERED').strip().upper()
    if simulate_outcome not in ALLOWED_SIMULATE_OUTCOMES:
        raise CommsTemplateError(f"simulate_outcome must be one of {ALLOWED_SIMULATE_OUTCOMES}")

    clicked = bool(data.get('clicked', False))
    if clicked and simulate_outcome != 'DELIVERED':
        raise CommsTemplateError("clicked=true is only valid when simulate_outcome is DELIVERED")

    return {
        'language': language,
        'variant_label': variant_label,
        'variables': variables,
        'recipient': recipient or 'preview@fixconnect.local',
        'dispatch_seed': dispatch_seed,
        'simulate_outcome': simulate_outcome,
        'clicked': clicked,
    }
