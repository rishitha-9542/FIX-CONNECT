"""
FIXCONNECT - Communications Templates, DLT Compliance & A/B Variant ORM Models
Tables are strictly prefixed with `cmt_`.
"""

from datetime import datetime, timezone
import json

from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


CHANNELS = ('SMS', 'WHATSAPP', 'EMAIL', 'PUSH')
EVENT_TRIGGERS = (
    'BOOKING_CONFIRMED',
    'TECH_DISPATCHED',
    'ESTIMATE_APPROVAL',
    'INVOICE_READY',
    'SLA_DELAY_ALERT',
)
TEMPLATE_STATUSES = ('DRAFT', 'APPROVED', 'ARCHIVED')
LANGUAGES = ('en', 'hi', 'te')
VARIANT_LABELS = ('CONTROL_A', 'VARIANT_B')
DELIVERY_STATUSES = ('RENDERED', 'DISPATCHED', 'DELIVERED', 'BOUNCED')


class CommsTemplate(db.Model):
    __tablename__ = 'cmt_templates'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    template_code = db.Column(db.String(64), unique=True, nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    channel = db.Column(db.Enum(*CHANNELS, name='cmt_channels'), nullable=False, index=True)
    event_trigger = db.Column(db.Enum(*EVENT_TRIGGERS, name='cmt_event_triggers'), nullable=False, index=True)
    dlt_template_id = db.Column(db.String(32), nullable=True, index=True)
    required_vars_json = db.Column(db.Text, nullable=False, default='[]')
    active_version = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.Enum(*TEMPLATE_STATUSES, name='cmt_template_statuses'), nullable=False, default='DRAFT', index=True)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    variants = db.relationship(
        'CommsTemplateVariant',
        backref='template',
        lazy=True,
        cascade='all, delete-orphan',
        order_by='CommsTemplateVariant.version_num.desc(), CommsTemplateVariant.language.asc(), CommsTemplateVariant.variant_label.asc()',
    )
    audit_logs = db.relationship(
        'CommsRenderAuditLog',
        backref='template',
        lazy=True,
        cascade='all, delete-orphan',
    )

    def get_required_vars(self):
        return json.loads(self.required_vars_json or '[]')

    def to_dict(self, include_variants: bool = False):
        payload = {
            'id': self.id,
            'template_code': self.template_code,
            'name': self.name,
            'channel': self.channel,
            'event_trigger': self.event_trigger,
            'dlt_template_id': self.dlt_template_id,
            'required_vars': self.get_required_vars(),
            'active_version': self.active_version,
            'status': self.status,
            'created_by_user_id': self.created_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_variants:
            payload['variants'] = [v.to_dict() for v in self.variants]
        else:
            payload['variants_count'] = len(self.variants)
        return payload


class CommsTemplateVariant(db.Model):
    __tablename__ = 'cmt_template_variants'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    variant_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    template_id = db.Column(
        db.Integer,
        db.ForeignKey('cmt_templates.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    language = db.Column(db.Enum(*LANGUAGES, name='cmt_languages'), nullable=False, default='en', index=True)
    variant_label = db.Column(db.Enum(*VARIANT_LABELS, name='cmt_variant_labels'), nullable=False, default='CONTROL_A')
    version_num = db.Column(db.Integer, nullable=False, default=1, index=True)
    subject_line = db.Column(db.String(200), nullable=True)
    body_text = db.Column(db.Text, nullable=False)
    traffic_weight_pct = db.Column(db.Integer, nullable=False, default=100)
    sent_count = db.Column(db.Integer, nullable=False, default=0)
    delivered_count = db.Column(db.Integer, nullable=False, default=0)
    clicked_count = db.Column(db.Integer, nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    audit_logs = db.relationship(
        'CommsRenderAuditLog',
        backref='variant',
        lazy=True,
        cascade='all, delete-orphan',
    )

    def to_dict(self):
        return {
            'id': self.id,
            'variant_ref': self.variant_ref,
            'template_id': self.template_id,
            'language': self.language,
            'variant_label': self.variant_label,
            'version_num': self.version_num,
            'subject_line': self.subject_line,
            'body_text': self.body_text,
            'traffic_weight_pct': self.traffic_weight_pct,
            'sent_count': self.sent_count,
            'delivered_count': self.delivered_count,
            'clicked_count': self.clicked_count,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class CommsRenderAuditLog(db.Model):
    __tablename__ = 'cmt_render_audit_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    audit_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    template_id = db.Column(
        db.Integer,
        db.ForeignKey('cmt_templates.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    variant_id = db.Column(
        db.Integer,
        db.ForeignKey('cmt_template_variants.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    channel = db.Column(db.Enum(*CHANNELS, name='cmt_audit_channels'), nullable=False, index=True)
    language = db.Column(db.Enum(*LANGUAGES, name='cmt_audit_languages'), nullable=False)
    recipient_masked = db.Column(db.String(120), nullable=False)
    rendered_preview = db.Column(db.Text, nullable=False)
    delivery_status = db.Column(
        db.Enum(*DELIVERY_STATUSES, name='cmt_delivery_statuses'),
        nullable=False,
        default='RENDERED',
        index=True,
    )
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'audit_ref': self.audit_ref,
            'template_id': self.template_id,
            'variant_id': self.variant_id,
            'channel': self.channel,
            'language': self.language,
            'recipient_masked': self.recipient_masked,
            'rendered_preview': self.rendered_preview,
            'delivery_status': self.delivery_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
