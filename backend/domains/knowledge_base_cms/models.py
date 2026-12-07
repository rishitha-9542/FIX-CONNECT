"""
FIXCONNECT - Knowledge Base CMS ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class KbSafetyArticle(db.Model):
    __tablename__ = 'kbc_articles'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    slug = db.Column(db.String(80), nullable=False, unique=True, index=True)
    appliance_type = db.Column(db.String(32), nullable=False, index=True)
    language_code = db.Column(db.String(12), nullable=False, default='en')
    title = db.Column(db.String(140), nullable=False)
    summary_text = db.Column(db.String(500), nullable=False)
    safety_warning = db.Column(db.String(255), nullable=False)
    helpful_votes = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(24), nullable=False, default='PUBLISHED', index=True)
    published_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'slug': self.slug,
            'appliance_type': self.appliance_type,
            'language_code': self.language_code,
            'title': self.title,
            'summary_text': self.summary_text,
            'safety_warning': self.safety_warning,
            'helpful_votes': self.helpful_votes,
            'status': self.status,
            'published_at': self.published_at.isoformat() if self.published_at else None,
        }


class ApplianceErrorCodeIndex(db.Model):
    __tablename__ = 'kbc_error_codes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    brand_name = db.Column(db.String(40), nullable=False, index=True)
    appliance_type = db.Column(db.String(32), nullable=False)
    error_code = db.Column(db.String(24), nullable=False, index=True)
    diagnosis_hint = db.Column(db.String(255), nullable=False)
    requires_technician = db.Column(db.Boolean, nullable=False, default=True)
    article_id = db.Column(
        db.Integer,
        db.ForeignKey('kbc_articles.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'brand_name': self.brand_name,
            'appliance_type': self.appliance_type,
            'error_code': self.error_code,
            'diagnosis_hint': self.diagnosis_hint,
            'requires_technician': bool(self.requires_technician),
            'article_id': self.article_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class KbArticleFeedbackVote(db.Model):
    __tablename__ = 'kbc_feedback_votes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    vote_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    article_id = db.Column(
        db.Integer,
        db.ForeignKey('kbc_articles.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    user_id = db.Column(db.Integer, nullable=False, index=True)
    is_helpful = db.Column(db.Boolean, nullable=False, default=True)
    comment = db.Column(db.String(200), nullable=True)
    voted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'vote_ref': self.vote_ref,
            'article_id': self.article_id,
            'user_id': self.user_id,
            'is_helpful': bool(self.is_helpful),
            'comment': self.comment,
            'voted_at': self.voted_at.isoformat() if self.voted_at else None,
        }


class KbTranslationVariant(db.Model):
    __tablename__ = 'kbc_translations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    article_id = db.Column(
        db.Integer,
        db.ForeignKey('kbc_articles.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    language_code = db.Column(db.String(12), nullable=False, index=True)
    translated_title = db.Column(db.String(140), nullable=False)
    translated_steps = db.Column(db.String(500), nullable=False)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'article_id': self.article_id,
            'language_code': self.language_code,
            'translated_title': self.translated_title,
            'translated_steps': self.translated_steps,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
