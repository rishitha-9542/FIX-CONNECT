"""
FIXCONNECT - Multilingual Localization (I18n) Business Service
Coordinates offline translations, user language preferences, and locale file distribution.
Strictly zero external translation APIs.
"""

import os
import json
from typing import Dict, Any, List, Optional
from backend.extensions import db
from backend.models.ai import SupportedLanguage, UserLanguagePreference

LOCALES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'frontend', 'locales'))


class I18nService:
    """Provides local translation dictionary lookups and user preference management."""

    _cached_locales: Dict[str, Dict[str, Any]] = {}

    @classmethod
    def get_supported_languages(cls) -> List[Dict[str, Any]]:
        """Returns list of active supported languages."""
        try:
            langs = SupportedLanguage.query.filter_by(is_active=True).all()
            if langs:
                return [l.to_dict() for l in langs]
        except Exception:
            pass

        # Default fallback if DB unreachable
        return [
            {'code': 'en', 'name': 'English', 'native_name': 'English', 'direction': 'ltr', 'is_active': True},
            {'code': 'te', 'name': 'Telugu', 'native_name': 'తెలుగు', 'direction': 'ltr', 'is_active': True},
            {'code': 'hi', 'name': 'Hindi', 'native_name': 'हिन्दी', 'direction': 'ltr', 'is_active': True}
        ]

    @classmethod
    def get_locale_translations(cls, lang_code: str) -> Dict[str, Any]:
        """
        Loads and caches translation dictionary from frontend/locales/<lang_code>.json.
        """
        code = lang_code.lower() if lang_code in ['en', 'te', 'hi'] else 'en'

        if code in cls._cached_locales:
            return cls._cached_locales[code]

        locale_path = os.path.join(LOCALES_DIR, f"{code}.json")
        if os.path.exists(locale_path):
            try:
                with open(locale_path, 'r', encoding='utf-8') as f:
                    translations = json.load(f)
                    cls._cached_locales[code] = translations
                    return translations
            except Exception as e:
                print(f"Error loading locale file {locale_path}: {e}")

        # If language file not yet generated or missing, return English or minimal fallback
        if code != 'en':
            return cls.get_locale_translations('en')

        return {}

    @classmethod
    def get_user_language_preference(cls, user_id: Optional[int]) -> str:
        """Retrieves stored language preference for a user."""
        if not user_id:
            return 'en'

        try:
            pref = UserLanguagePreference.query.filter_by(user_id=user_id).first()
            if pref and pref.language_code:
                return pref.language_code
        except Exception:
            pass

        return 'en'

    @classmethod
    def set_user_language_preference(cls, user_id: int, lang_code: str) -> bool:
        """Sets stored language preference for a user."""
        if not user_id or lang_code not in ['en', 'te', 'hi']:
            return False

        try:
            pref = UserLanguagePreference.query.filter_by(user_id=user_id).first()
            if not pref:
                pref = UserLanguagePreference(user_id=user_id, language_code=lang_code)
                db.session.add(pref)
            else:
                pref.language_code = lang_code

            db.session.commit()
            return True
        except Exception:
            db.session.rollback()
            return False

    @classmethod
    def translate_key(cls, key: str, lang_code: str = 'en', default: Optional[str] = None) -> str:
        """Translates a specific dot-notation key (e.g. 'common.find_technician')."""
        translations = cls.get_locale_translations(lang_code)
        parts = key.split('.')
        current = translations
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return default or key
        return str(current) if current else (default or key)
