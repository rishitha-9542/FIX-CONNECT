"""
FIXCONNECT - Multilingual (I18n) API Routes
Provides endpoints for retrieving active languages, locale JSON dictionaries,
and managing customer language preferences.
Zero external translation APIs.
"""

from flask import Blueprint, request, session
from backend.middleware.auth_middleware import get_current_user
from backend.services.i18n_service import I18nService
from backend.utils.response import ApiResponse

i18n_bp = Blueprint('i18n', __name__, url_prefix='/api/i18n')


@i18n_bp.route('/languages', methods=['GET'])
def get_supported_languages():
    """Returns all active supported languages in the system."""
    languages = I18nService.get_supported_languages()
    return ApiResponse.success(languages, "Supported languages retrieved.")


@i18n_bp.route('/locales/<string:lang_code>', methods=['GET'])
def get_locale_translations(lang_code):
    """
    Returns full translation key-value dictionary for the given language code ('en', 'te', 'hi').
    Used by frontend for dynamic client-side translation.
    """
    translations = I18nService.get_locale_translations(lang_code)
    return ApiResponse.success(translations, f"Translations for '{lang_code}' retrieved.")


@i18n_bp.route('/preference', methods=['GET', 'POST'])
def handle_language_preference():
    """
    GET: Returns the language preference for current session / user.
    POST: Updates language preference for current user. Payload: { "language_code": "te" }
    """
    current_user = get_current_user()
    user_id = current_user.id if current_user else None

    if request.method == 'GET':
        lang = session.get('language_code')
        if not lang and user_id:
            lang = I18nService.get_user_language_preference(user_id)
        if not lang:
            lang = 'en'
        return ApiResponse.success({'language_code': lang}, "Language preference retrieved.")

    # POST
    data = request.get_json() or {}
    lang_code = data.get('language_code', 'en').lower()
    if lang_code not in ['en', 'te', 'hi']:
        return ApiResponse.bad_request("Unsupported language code. Choose 'en', 'te', or 'hi'.")

    # Store in session
    session['language_code'] = lang_code

    # Store in database if logged in
    if user_id:
        I18nService.set_user_language_preference(user_id, lang_code)

    return ApiResponse.success({'language_code': lang_code}, f"Language preference set to '{lang_code}'.")
