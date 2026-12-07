"""
FIXCONNECT - Customer Feedback, NPS Surveys & Review Moderation ORM Models
Tables prefixed with `cf_` for CSAT survey templates, post-repair NPS & 4-dimension responses,
review moderation tickets, and automated detractor recovery actions.
"""

from datetime import datetime, timezone
from decimal import Decimal
import json

from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _safe_json(raw: str | None, default):
    if not raw:
        return default
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return default


APPLIANCE_SEGMENTS = (
    'ALL',
    'AC',
    'REFRIGERATOR',
    'WASHING_MACHINE',
    'TV',
    'MICROWAVE',
    'RO_PURIFIER',
    'LAPTOP',
)

SURVEY_CHANNELS = ('IN_APP', 'WEB', 'WHATSAPP', 'EMAIL')
NPS_CATEGORIES = ('PROMOTER', 'PASSIVE', 'DETRACTOR')
SENTIMENT_LABELS = ('POSITIVE', 'NEUTRAL', 'NEGATIVE', 'CRITICAL')

MODERATION_STATUSES = (
    'PENDING_REVIEW',
    'APPROVED',
    'FLAGGED',
    'HIDDEN',
    'ESCALATED',
)

MODERATION_REASON_CODES = (
    'NONE',
    'PROFANITY',
    'SPAM_OR_PROMO',
    'PII_LEAK',
    'HARASSMENT',
    'OFF_TOPIC',
    'DISPUTED_CLAIM',
)

RECOVERY_STATUSES = (
    'OPEN',
    'OUTREACH_IN_PROGRESS',
    'COMPENSATED',
    'RESOLVED',
    'CLOSED_UNREACHABLE',
)

RECOVERY_PRIORITIES = ('CRITICAL', 'HIGH', 'MEDIUM')
RECOVERY_CHANNELS = ('PHONE_CALL', 'WHATSAPP', 'EMAIL', 'CALLBACK_SCHEDULED')

DEFAULT_DIMENSION_WEIGHTS = {
    'punctuality': 0.25,
    'cleanliness': 0.20,
    'transparency': 0.30,
    'explanation_clarity': 0.25,
}


class CsatSurveyTemplate(db.Model):
    __tablename__ = 'cf_survey_templates'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    template_code = db.Column(db.String(48), unique=True, nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    appliance_segment = db.Column(db.String(40), nullable=False, default='ALL', index=True)
    nps_question = db.Column(db.String(300), nullable=False)
    dimension_weights_json = db.Column(db.Text, nullable=False)
    follow_up_prompts_json = db.Column(db.Text, nullable=False, default='[]')
    auto_detractor_threshold = db.Column(db.Integer, nullable=False, default=6)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    version = db.Column(db.Integer, nullable=False, default=1)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    responses = db.relationship('PostRepairSurveyResponse', backref='template', lazy='dynamic')

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'template_code': self.template_code,
            'title': self.title,
            'appliance_segment': self.appliance_segment,
            'nps_question': self.nps_question,
            'dimension_weights': _safe_json(self.dimension_weights_json, dict(DEFAULT_DIMENSION_WEIGHTS)),
            'follow_up_prompts': _safe_json(self.follow_up_prompts_json, []),
            'auto_detractor_threshold': int(self.auto_detractor_threshold),
            'is_active': bool(self.is_active),
            'version': int(self.version),
            'created_by_user_id': self.created_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class PostRepairSurveyResponse(db.Model):
    __tablename__ = 'cf_survey_responses'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    response_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    template_id = db.Column(db.Integer, db.ForeignKey('cf_survey_templates.id', ondelete='SET NULL'), nullable=True, index=True)
    booking_id = db.Column(db.String(32), db.ForeignKey('bookings.id', ondelete='CASCADE'), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='CASCADE'), nullable=False, index=True)
    technician_id = db.Column(db.Integer, db.ForeignKey('technicians.id', ondelete='CASCADE'), nullable=False, index=True)
    customer_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    channel = db.Column(db.String(24), nullable=False, default='IN_APP')
    nps_score = db.Column(db.Integer, nullable=False, index=True)
    nps_category = db.Column(db.String(16), nullable=False, index=True)
    punctuality_rating = db.Column(db.Integer, nullable=False)
    cleanliness_rating = db.Column(db.Integer, nullable=False)
    transparency_rating = db.Column(db.Integer, nullable=False)
    explanation_clarity_rating = db.Column(db.Integer, nullable=False)
    weighted_csat_score = db.Column(db.Float, nullable=False)
    review_title = db.Column(db.String(140), nullable=True)
    review_comment = db.Column(db.Text, nullable=True)
    sentiment_label = db.Column(db.String(20), nullable=False, default='NEUTRAL', index=True)
    sentiment_score = db.Column(db.Float, nullable=False, default=0.0)
    extracted_tags_json = db.Column(db.Text, nullable=False, default='[]')
    is_public_published = db.Column(db.Boolean, nullable=False, default=False, index=True)
    cohort_month = db.Column(db.String(7), nullable=False, index=True)
    appliance_category = db.Column(db.String(60), nullable=False, default='GENERAL', index=True)
    submitted_at = db.Column(db.DateTime, default=_utcnow, nullable=False, index=True)

    moderation_ticket = db.relationship(
        'ReviewModerationTicket',
        backref='survey_response',
        uselist=False,
        cascade='all, delete-orphan',
    )
    detractor_recovery = db.relationship(
        'DetractorRecoveryAction',
        backref='survey_response',
        uselist=False,
        cascade='all, delete-orphan',
    )

    def to_dict(self, include_comment: bool = True) -> dict:
        csat_val = round(float(self.weighted_csat_score or 0.0), 2)
        csat_pct = round((csat_val / 5.0) * 100.0, 2)
        comment_text = self.review_comment
        if not include_comment:
            comment_text = '[Hidden by moderation]'
        elif self.moderation_ticket and self.moderation_ticket.redacted_comment:
            comment_text = self.moderation_ticket.redacted_comment

        return {
            'id': self.id,
            'response_ref': self.response_ref,
            'template_id': self.template_id,
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'technician_id': self.technician_id,
            'customer_user_id': self.customer_user_id,
            'channel': self.channel,
            'nps_score': int(self.nps_score),
            'nps_category': self.nps_category,
            'dimensions': {
                'punctuality': int(self.punctuality_rating),
                'cleanliness': int(self.cleanliness_rating),
                'transparency': int(self.transparency_rating),
                'explanation_clarity': int(self.explanation_clarity_rating),
            },
            'weighted_csat_score': csat_val,
            'csat_pct': csat_pct,
            'review_title': self.review_title,
            'review_comment': comment_text,
            'sentiment_label': self.sentiment_label,
            'sentiment_score': round(float(self.sentiment_score or 0.0), 3),
            'extracted_tags': _safe_json(self.extracted_tags_json, []),
            'is_public_published': bool(self.is_public_published),
            'cohort_month': self.cohort_month,
            'appliance_category': self.appliance_category,
            'moderation_status': self.moderation_ticket.status if self.moderation_ticket else 'PENDING_REVIEW',
            'detractor_recovery_status': self.detractor_recovery.status if self.detractor_recovery else None,
            'submitted_at': self.submitted_at.isoformat() if self.submitted_at else None,
        }


class ReviewModerationTicket(db.Model):
    __tablename__ = 'cf_review_moderations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ticket_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    survey_response_id = db.Column(
        db.Integer,
        db.ForeignKey('cf_survey_responses.id', ondelete='CASCADE'),
        unique=True,
        nullable=False,
        index=True,
    )
    status = db.Column(db.String(24), nullable=False, default='PENDING_REVIEW', index=True)
    auto_flagged = db.Column(db.Boolean, nullable=False, default=False)
    reason_code = db.Column(db.String(32), nullable=False, default='NONE')
    flagged_terms_json = db.Column(db.Text, nullable=False, default='[]')
    toxicity_score = db.Column(db.Float, nullable=False, default=0.0)
    moderator_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    moderator_notes = db.Column(db.Text, nullable=True)
    redacted_comment = db.Column(db.Text, nullable=True)
    decided_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        resp = self.survey_response
        return {
            'id': self.id,
            'ticket_ref': self.ticket_ref,
            'survey_response_id': self.survey_response_id,
            'booking_id': resp.booking_id if resp else None,
            'technician_id': resp.technician_id if resp else None,
            'nps_score': resp.nps_score if resp else None,
            'review_title': resp.review_title if resp else None,
            'review_comment': resp.review_comment if resp else None,
            'redacted_comment': self.redacted_comment,
            'status': self.status,
            'auto_flagged': bool(self.auto_flagged),
            'reason_code': self.reason_code,
            'flagged_terms': _safe_json(self.flagged_terms_json, []),
            'toxicity_score': round(float(self.toxicity_score or 0.0), 3),
            'moderator_user_id': self.moderator_user_id,
            'moderator_notes': self.moderator_notes,
            'decided_at': self.decided_at.isoformat() if self.decided_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class DetractorRecoveryAction(db.Model):
    __tablename__ = 'cf_detractor_recoveries'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    recovery_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    survey_response_id = db.Column(
        db.Integer,
        db.ForeignKey('cf_survey_responses.id', ondelete='CASCADE'),
        unique=True,
        nullable=False,
        index=True,
    )
    booking_id = db.Column(db.String(32), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='CASCADE'), nullable=False, index=True)
    technician_id = db.Column(db.Integer, db.ForeignKey('technicians.id', ondelete='CASCADE'), nullable=False, index=True)
    nps_score = db.Column(db.Integer, nullable=False)
    priority = db.Column(db.String(16), nullable=False, default='HIGH', index=True)
    status = db.Column(db.String(32), nullable=False, default='OPEN', index=True)
    assigned_admin_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    outreach_channel = db.Column(db.String(32), nullable=True)
    root_cause_category = db.Column(db.String(64), nullable=True)
    resolution_notes = db.Column(db.Text, nullable=True)
    compensation_inr = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal('0.00'))
    follow_up_nps_score = db.Column(db.Integer, nullable=True)
    sla_due_at = db.Column(db.DateTime, nullable=False)
    first_contacted_at = db.Column(db.DateTime, nullable=True)
    resolved_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    def to_dict(self, reference_now: datetime | None = None) -> dict:
        now = reference_now or _utcnow()
        is_terminal = self.status in ('RESOLVED', 'CLOSED_UNREACHABLE')
        sla_breached = bool(not is_terminal and self.sla_due_at and now > self.sla_due_at)
        resp = self.survey_response
        return {
            'id': self.id,
            'recovery_ref': self.recovery_ref,
            'survey_response_id': self.survey_response_id,
            'booking_id': self.booking_id,
            'customer_id': self.customer_id,
            'technician_id': self.technician_id,
            'nps_score': int(self.nps_score),
            'priority': self.priority,
            'status': self.status,
            'assigned_admin_user_id': self.assigned_admin_user_id,
            'outreach_channel': self.outreach_channel,
            'root_cause_category': self.root_cause_category,
            'resolution_notes': self.resolution_notes,
            'compensation_inr': float(self.compensation_inr or 0),
            'follow_up_nps_score': int(self.follow_up_nps_score) if self.follow_up_nps_score is not None else None,
            'sla_due_at': self.sla_due_at.isoformat() if self.sla_due_at else None,
            'sla_breached': sla_breached,
            'first_contacted_at': self.first_contacted_at.isoformat() if self.first_contacted_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'review_comment': resp.review_comment if resp else None,
            'sentiment_label': resp.sentiment_label if resp else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
