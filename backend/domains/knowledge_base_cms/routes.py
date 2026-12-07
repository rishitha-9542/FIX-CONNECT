"""
FIXCONNECT - Knowledge Base CMS REST Blueprint (/api/kb-cms)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.domains.knowledge_base_cms.service import KnowledgeBaseCmsService
from backend.domains.knowledge_base_cms.validators import KnowledgeBaseError
from backend.middleware.auth_middleware import admin_required, login_required
from backend.utils.response import api_error, api_success

knowledge_base_cms_bp = Blueprint(
    'knowledge_base_cms',
    __name__,
    url_prefix='/api/kb-cms',
)


def _handle_kbc_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except KnowledgeBaseError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@knowledge_base_cms_bp.route('/overview', methods=['GET'])
@login_required
@_handle_kbc_errors
def get_overview():
    return api_success(data=KnowledgeBaseCmsService.get_overview())


@knowledge_base_cms_bp.route('/articles', methods=['POST'])
@admin_required
@_handle_kbc_errors
def publish_article():
    payload = request.get_json(silent=True) or {}
    res = KnowledgeBaseCmsService.publish_article(
        title=payload.get('title', ''),
        appliance_type=payload.get('appliance_type', ''),
        summary_text=payload.get('summary_text', ''),
        safety_warning=payload.get('safety_warning', ''),
        language_code=payload.get('language_code', 'en'),
        hi_title=payload.get('hi_title', ''),
    )
    return api_success(data=res, message='Article published', status_code=201)


@knowledge_base_cms_bp.route('/error-codes', methods=['POST'])
@admin_required
@_handle_kbc_errors
def index_error_code():
    payload = request.get_json(silent=True) or {}
    res = KnowledgeBaseCmsService.index_error_code(
        brand_name=payload.get('brand_name', ''),
        appliance_type=payload.get('appliance_type', ''),
        error_code=payload.get('error_code', ''),
        diagnosis_hint=payload.get('diagnosis_hint', ''),
        requires_technician=bool(payload.get('requires_technician', True)),
        article_id=payload.get('article_id'),
    )
    return api_success(data=res, message='Error code indexed', status_code=201)


@knowledge_base_cms_bp.route('/lookup', methods=['GET'])
@login_required
@_handle_kbc_errors
def lookup_code():
    code_q = request.args.get('error_code', '')
    brand_q = request.args.get('brand_name', '')
    return api_success(data=KnowledgeBaseCmsService.lookup_error_code(code_q, brand_q))


@knowledge_base_cms_bp.route('/articles/<int:article_id>/vote', methods=['POST'])
@login_required
@_handle_kbc_errors
def vote_article(article_id):
    payload = request.get_json(silent=True) or {}
    res = KnowledgeBaseCmsService.vote_article(
        article_id=article_id,
        user_id=g.current_user.id,
        is_helpful=bool(payload.get('is_helpful', True)),
        comment=payload.get('comment', ''),
    )
    return api_success(data=res, message='Feedback recorded', status_code=201)
