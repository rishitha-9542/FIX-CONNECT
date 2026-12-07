"""
FIXCONNECT - Customer Feedback Validators, Domain Exceptions & State Transition Rules
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
from typing import Any

from backend.domains.customer_feedback.models import (
    APPLIANCE_SEGMENTS,
    DEFAULT_DIMENSION_WEIGHTS,
    MODERATION_REASON_CODES,
    MODERATION_STATUSES,
    RECOVERY_CHANNELS,
    RECOVERY_STATUSES,
    SURVEY_CHANNELS,
)

MONTH_RE = re.compile(r'^\d{4}-(0[1-9]|1[0-2])$')
CODE_RE = re.compile(r'^[A-Za-z0-9\-_]{3,48}$')

DIMENSION_KEYS = ('punctuality', 'cleanliness', 'transparency', 'explanation_clarity')

MODERATION_TRANSITIONS = {
    'PENDING_REVIEW': {'APPROVED', 'FLAGGED', 'HIDDEN', 'ESCALATED'},
    'FLAGGED': {'APPROVED', 'HIDDEN', 'ESCALATED'},
    'ESCALATED': {'APPROVED', 'HIDDEN', 'FLAGGED'},
    'HIDDEN': {'APPROVED', 'ESCALATED'},
    'APPROVED': {'FLAGGED', 'HIDDEN', 'ESCALATED'},
}

RECOVERY_TRANSITIONS = {
    'OPEN': {'OUTREACH_IN_PROGRESS', 'COMPENSATED', 'RESOLVED', 'CLOSED_UNREACHABLE'},
    'OUTREACH_IN_PROGRESS': {'COMPENSATED', 'RESOLVED', 'CLOSED_UNREACHABLE'},
    'COMPENSATED': {'RESOLVED', 'CLOSED_UNREACHABLE'},
    'CLOSED_UNREACHABLE': {'OUTREACH_IN_PROGRESS', 'RESOLVED'},
    'RESOLVED': set(),
}


class CustomerFeedbackError(Exception):
    status_code = 400

    def __init__(self, message: str, status_code: int | None = None, errors: dict | None = None):
        super().__init__(message)
        self.message = message
        self.errors = errors
        if status_code is not None:
            self.status_code = status_code


class FeedbackValidationError(CustomerFeedbackError):
    status_code = 400


class FeedbackForbiddenError(CustomerFeedbackError):
    status_code = 403


class FeedbackNotFoundError(CustomerFeedbackError):
    status_code = 404


class FeedbackConflictError(CustomerFeedbackError):
    status_code = 409


def parse_int_range(value: Any, field: str, min_val: int, max_val: int, default: int | None = None) -> int:
    if value is None or (isinstance(value, str) and value.strip() == ''):
        if default is not None:
            return default
        raise FeedbackValidationError(f"{field} is required.")
    if isinstance(value, bool):
        raise FeedbackValidationError(f"{field} must be an integer between {min_val} and {max_val}.")
    try:
        if isinstance(value, float) and not value.is_integer():
            raise ValueError("non-integer")
        num = int(str(value).strip())
    except (ValueError, TypeError) as exc:
        raise FeedbackValidationError(f"{field} must be an integer between {min_val} and {max_val}.") from exc
    if num < min_val or num > max_val:
        raise FeedbackValidationError(f"{field} must be between {min_val} and {max_val}.")
    return num


def parse_decimal_range(
    value: Any,
    field: str,
    min_val: Decimal = Decimal('0.00'),
    max_val: Decimal | None = None,
    default: Decimal | None = None,
) -> Decimal:
    if value is None or (isinstance(value, str) and value.strip() == ''):
        if default is not None:
            return default.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        raise FeedbackValidationError(f"{field} is required.")
    if isinstance(value, bool):
        raise FeedbackValidationError(f"{field} must be a valid decimal.")
    try:
        dec = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise FeedbackValidationError(f"{field} must be a valid decimal.") from exc
    if not dec.is_finite():
        raise FeedbackValidationError(f"{field} must be finite.")
    if dec < min_val:
        raise FeedbackValidationError(f"{field} must be >= {min_val}.")
    if max_val is not None and dec > max_val:
        raise FeedbackValidationError(f"{field} must be <= {max_val}.")
    return dec.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def validate_enum(value: Any, allowed: tuple[str, ...], field: str, default: str | None = None) -> str:
    if value is None or str(value).strip() == '':
        if default is not None:
            return default
        raise FeedbackValidationError(f"{field} is required.")
    norm = str(value).strip().upper()
    if norm not in allowed:
        raise FeedbackValidationError(f"Invalid {field} '{value}'. Allowed: {', '.join(allowed)}.")
    return norm


def validate_month_opt(value: Any, field: str = 'cohort_month') -> str | None:
    if value is None or str(value).strip() == '':
        return None
    cleaned = str(value).strip()
    if not MONTH_RE.match(cleaned):
        raise FeedbackValidationError(f"{field} must be in YYYY-MM format.")
    return cleaned


def validate_dimension_weights(raw_weights: Any) -> dict[str, float]:
    if raw_weights is None:
        return dict(DEFAULT_DIMENSION_WEIGHTS)
    if not isinstance(raw_weights, dict):
        raise FeedbackValidationError("dimension_weights must be a JSON object.")

    missing = [k for k in DIMENSION_KEYS if k not in raw_weights]
    if missing:
        raise FeedbackValidationError(f"dimension_weights missing keys: {', '.join(missing)}.")

    cleaned: dict[str, float] = {}
    total = 0.0
    for key in DIMENSION_KEYS:
        val = raw_weights[key]
        if isinstance(val, bool):
            raise FeedbackValidationError(f"dimension_weights.{key} must be numeric.")
        try:
            fval = float(val)
        except (TypeError, ValueError) as exc:
            raise FeedbackValidationError(f"dimension_weights.{key} must be numeric.") from exc
        if fval <= 0.0 or fval > 1.0:
            raise FeedbackValidationError(f"dimension_weights.{key} must be > 0 and <= 1.")
        cleaned[key] = round(fval, 4)
        total += fval

    if abs(total - 1.0) > 0.015:
        raise FeedbackValidationError(f"dimension_weights must sum to 1.00 (got {total:.4f}).")
    return cleaned


def validate_template_payload(payload: dict, partial: bool = False) -> dict:
    if not isinstance(payload, dict):
        raise FeedbackValidationError("Request payload must be a JSON object.")

    result: dict[str, Any] = {}

    if not partial or 'title' in payload:
        title = str(payload.get('title') or '').strip()
        if len(title) < 3 or len(title) > 160:
            raise FeedbackValidationError("title must be between 3 and 160 characters.")
        result['title'] = title

    if 'template_code' in payload and payload.get('template_code') is not None:
        code = str(payload['template_code']).strip().upper()
        if not CODE_RE.match(code):
            raise FeedbackValidationError("template_code must be 3-48 alphanumeric/hyphen/underscore characters.")
        result['template_code'] = code
    elif not partial:
        result['template_code'] = None

    if not partial or 'appliance_segment' in payload:
        result['appliance_segment'] = validate_enum(
            payload.get('appliance_segment'),
            APPLIANCE_SEGMENTS,
            'appliance_segment',
            default='ALL',
        )

    if not partial or 'nps_question' in payload:
        q = str(payload.get('nps_question') or '').strip()
        if not q and not partial:
            q = "How likely are you to recommend FixConnect repair service to a friend or neighbor?"
        if len(q) < 10 or len(q) > 300:
            raise FeedbackValidationError("nps_question must be between 10 and 300 characters.")
        result['nps_question'] = q

    if not partial or 'dimension_weights' in payload:
        result['dimension_weights'] = validate_dimension_weights(payload.get('dimension_weights'))

    if not partial or 'follow_up_prompts' in payload:
        prompts = payload.get('follow_up_prompts')
        if prompts is None:
            result['follow_up_prompts'] = []
        elif not isinstance(prompts, list) or len(prompts) > 10:
            raise FeedbackValidationError("follow_up_prompts must be a list of at most 10 strings.")
        else:
            result['follow_up_prompts'] = [str(p).strip()[:200] for p in prompts if str(p).strip()]

    if not partial or 'auto_detractor_threshold' in payload:
        result['auto_detractor_threshold'] = parse_int_range(
            payload.get('auto_detractor_threshold'),
            'auto_detractor_threshold',
            0,
            8,
            default=6,
        )

    if 'is_active' in payload:
        if not isinstance(payload['is_active'], bool):
            raise FeedbackValidationError("is_active must be a boolean.")
        result['is_active'] = payload['is_active']
    elif not partial:
        result['is_active'] = True

    return result


def validate_survey_submission(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise FeedbackValidationError("Request payload must be a JSON object.")

    booking_id = str(payload.get('booking_id') or '').strip().upper()
    if not booking_id or len(booking_id) > 32:
        raise FeedbackValidationError("booking_id is required and must be <= 32 characters.")

    nps_score = parse_int_range(payload.get('nps_score'), 'nps_score', 0, 10)
    punctuality = parse_int_range(payload.get('punctuality_rating'), 'punctuality_rating', 1, 5)
    cleanliness = parse_int_range(payload.get('cleanliness_rating'), 'cleanliness_rating', 1, 5)
    transparency = parse_int_range(payload.get('transparency_rating'), 'transparency_rating', 1, 5)
    explanation = parse_int_range(payload.get('explanation_clarity_rating'), 'explanation_clarity_rating', 1, 5)

    channel = validate_enum(payload.get('channel'), SURVEY_CHANNELS, 'channel', default='IN_APP')

    review_title = payload.get('review_title')
    if review_title is not None:
        review_title = str(review_title).strip()
        if len(review_title) > 140:
            raise FeedbackValidationError("review_title must be <= 140 characters.")
        if not review_title:
            review_title = None

    review_comment = payload.get('review_comment')
    if review_comment is not None:
        review_comment = str(review_comment).strip()
        if len(review_comment) > 2000:
            raise FeedbackValidationError("review_comment must be <= 2000 characters.")
        if not review_comment:
            review_comment = None

    template_id = payload.get('template_id')
    if template_id is not None and str(template_id).strip() != '':
        template_id = parse_int_range(template_id, 'template_id', 1, 10**9)
    else:
        template_id = None

    return {
        'booking_id': booking_id,
        'template_id': template_id,
        'channel': channel,
        'nps_score': nps_score,
        'punctuality_rating': punctuality,
        'cleanliness_rating': cleanliness,
        'transparency_rating': transparency,
        'explanation_clarity_rating': explanation,
        'review_title': review_title,
        'review_comment': review_comment,
    }


def validate_moderation_decision(current_status: str, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise FeedbackValidationError("Request payload must be a JSON object.")

    target_status = validate_enum(payload.get('status'), MODERATION_STATUSES, 'status')
    allowed_next = MODERATION_TRANSITIONS.get(current_status, set())
    if target_status != current_status and target_status not in allowed_next:
        raise FeedbackValidationError(
            f"Cannot transition moderation ticket from '{current_status}' to '{target_status}'."
        )

    reason_code = validate_enum(
        payload.get('reason_code'),
        MODERATION_REASON_CODES,
        'reason_code',
        default='NONE',
    )
    if target_status in ('FLAGGED', 'HIDDEN', 'ESCALATED') and reason_code == 'NONE':
        raise FeedbackValidationError(
            f"reason_code other than NONE is required when setting moderation status to '{target_status}'."
        )

    notes = str(payload.get('moderator_notes') or '').strip()
    if len(notes) > 1000:
        raise FeedbackValidationError("moderator_notes must be <= 1000 characters.")

    apply_redaction = bool(payload.get('apply_redaction', False))
    return {
        'status': target_status,
        'reason_code': reason_code,
        'moderator_notes': notes or None,
        'apply_redaction': apply_redaction,
    }


def validate_recovery_update(current_status: str, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise FeedbackValidationError("Request payload must be a JSON object.")

    target_status = validate_enum(payload.get('status'), RECOVERY_STATUSES, 'status')
    allowed_next = RECOVERY_TRANSITIONS.get(current_status, set())
    if target_status != current_status and target_status not in allowed_next:
        raise FeedbackValidationError(
            f"Cannot transition detractor recovery from '{current_status}' to '{target_status}'."
        )

    outreach_channel = None
    if payload.get('outreach_channel') is not None and str(payload.get('outreach_channel')).strip() != '':
        outreach_channel = validate_enum(payload.get('outreach_channel'), RECOVERY_CHANNELS, 'outreach_channel')

    compensation_inr = parse_decimal_range(
        payload.get('compensation_inr'),
        'compensation_inr',
        min_val=Decimal('0.00'),
        max_val=Decimal('10000.00'),
        default=Decimal('0.00'),
    )
    if target_status == 'COMPENSATED' and compensation_inr <= Decimal('0.00'):
        raise FeedbackValidationError("compensation_inr must be > 0 when marking recovery as COMPENSATED.")

    follow_up_nps = None
    if payload.get('follow_up_nps_score') is not None and str(payload.get('follow_up_nps_score')).strip() != '':
        follow_up_nps = parse_int_range(payload.get('follow_up_nps_score'), 'follow_up_nps_score', 0, 10)

    root_cause = str(payload.get('root_cause_category') or '').strip().upper()[:64] or None
    notes = str(payload.get('resolution_notes') or '').strip()
    if target_status in ('RESOLVED', 'COMPENSATED') and len(notes) < 5:
        raise FeedbackValidationError("resolution_notes (>= 5 chars) is required for COMPENSATED or RESOLVED status.")
    if len(notes) > 1500:
        raise FeedbackValidationError("resolution_notes must be <= 1500 characters.")

    return {
        'status': target_status,
        'outreach_channel': outreach_channel,
        'compensation_inr': compensation_inr,
        'follow_up_nps_score': follow_up_nps,
        'root_cause_category': root_cause,
        'resolution_notes': notes or None,
    }
