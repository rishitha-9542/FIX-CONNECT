"""
FIXCONNECT - Knowledge Base CMS Service
"""

import uuid

from backend.domains.knowledge_base_cms.models import (
    ApplianceErrorCodeIndex,
    KbArticleFeedbackVote,
    KbSafetyArticle,
    KbTranslationVariant,
)
from backend.domains.knowledge_base_cms.validators import (
    KnowledgeBaseError,
    validate_article_payload,
)
from backend.extensions import db


class KnowledgeBaseCmsService:
    @staticmethod
    def publish_article(title, appliance_type, summary_text, safety_warning, language_code='en', hi_title=''):
        clean_title, appliance, warning, summary = validate_article_payload(
            title,
            appliance_type,
            safety_warning,
            summary_text,
        )
        slug = f"{appliance.lower()}-{uuid.uuid4().hex[:8]}"
        article = KbSafetyArticle(
            slug=slug,
            appliance_type=appliance,
            language_code=(language_code or 'en')[:12],
            title=clean_title[:140],
            summary_text=summary[:500],
            safety_warning=warning[:255],
            helpful_votes=0,
            status='PUBLISHED',
        )
        db.session.add(article)
        db.session.flush()

        translation = None
        if hi_title:
            translation = KbTranslationVariant(
                article_id=article.id,
                language_code='hi',
                translated_title=hi_title[:140],
                translated_steps=summary[:500],
            )
            db.session.add(translation)

        db.session.commit()
        return {
            'article': article.to_dict(),
            'translation': translation.to_dict() if translation else None,
        }

    @staticmethod
    def index_error_code(brand_name, appliance_type, error_code, diagnosis_hint, requires_technician=True, article_id=None):
        brand = (brand_name or '').strip().upper()
        code = (error_code or '').strip().upper()
        appliance = (appliance_type or '').strip().upper()
        hint = (diagnosis_hint or '').strip()
        if not brand or not code or not appliance or not hint:
            raise KnowledgeBaseError('Brand, appliance type, error code and diagnosis hint are required')
        row = ApplianceErrorCodeIndex(
            brand_name=brand[:40],
            appliance_type=appliance[:32],
            error_code=code[:24],
            diagnosis_hint=hint[:255],
            requires_technician=bool(requires_technician),
            article_id=article_id,
        )
        db.session.add(row)
        db.session.commit()
        return row.to_dict()

    @staticmethod
    def lookup_error_code(code_query='', brand_query=''):
        q = ApplianceErrorCodeIndex.query
        if code_query:
            q = q.filter(ApplianceErrorCodeIndex.error_code == code_query.strip().upper())
        if brand_query:
            q = q.filter(ApplianceErrorCodeIndex.brand_name == brand_query.strip().upper())
        return [r.to_dict() for r in q.order_by(ApplianceErrorCodeIndex.id.desc()).all()]

    @staticmethod
    def vote_article(article_id, user_id, is_helpful=True, comment=''):
        article = db.session.get(KbSafetyArticle, article_id)
        if not article:
            raise KnowledgeBaseError('Knowledge base article not found', status_code=404)
        if is_helpful:
            article.helpful_votes += 1
        vote = KbArticleFeedbackVote(
            vote_ref=f'KBV-{uuid.uuid4().hex[:8].upper()}',
            article_id=article.id,
            user_id=user_id,
            is_helpful=bool(is_helpful),
            comment=(comment or '')[:200],
        )
        db.session.add(vote)
        db.session.commit()
        return {'article': article.to_dict(), 'vote': vote.to_dict()}

    @staticmethod
    def get_overview():
        articles = KbSafetyArticle.query.order_by(KbSafetyArticle.id.desc()).all()
        codes = ApplianceErrorCodeIndex.query.order_by(ApplianceErrorCodeIndex.id.desc()).all()
        votes = KbArticleFeedbackVote.query.order_by(KbArticleFeedbackVote.id.desc()).limit(50).all()
        return {
            'articles': [a.to_dict() for a in articles],
            'error_codes': [c.to_dict() for c in codes],
            'votes': [v.to_dict() for v in votes],
        }
