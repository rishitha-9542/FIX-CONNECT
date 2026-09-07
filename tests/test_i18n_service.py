"""
FIXCONNECT - Test Suite: I18n & Multilingual Localization Service
Validates locale dictionary loading, key translations, and language preference management.
"""

from backend.services.i18n_service import I18nService


def test_supported_languages_list():
    """Verifies that English, Telugu, and Hindi are active supported languages."""
    langs = I18nService.get_supported_languages()
    assert len(langs) >= 3
    codes = [l['code'] for l in langs]
    assert 'en' in codes
    assert 'te' in codes
    assert 'hi' in codes


def test_locale_dictionaries_load_cleanly():
    """Verifies that all 3 locale JSON files load with valid keys."""
    for code in ['en', 'te', 'hi']:
        loc = I18nService.get_locale_translations(code)
        assert loc is not None
        assert 'common' in loc
        assert 'nav' in loc
        assert 'auth' in loc
        assert 'ai' in loc
        assert 'booking' in loc
        assert 'statuses' in loc


def test_translation_key_resolution():
    """Tests dot-notation key lookup in English, Telugu, and Hindi."""
    assert I18nService.translate_key('common.app_name', 'en') == "FixConnect"
    assert "ఫిక్స్‌కనెక్ట్" in I18nService.translate_key('common.app_name', 'te')
    assert "फिक्सकनेक्ट" in I18nService.translate_key('common.app_name', 'hi')

    assert I18nService.translate_key('common.fixed_inspection_fee', 'en') == "Fixed Doorstep Inspection Fee: ₹199"


def test_fallback_on_missing_key():
    """Tests graceful fallback when an invalid key is queried."""
    val = I18nService.translate_key('nonexistent.key.xyz', 'en', default="Default Value")
    assert val == "Default Value"


def test_user_language_preference_management(client):
    """Tests saving and retrieving language preference for a user."""
    # Test setting preference
    success = I18nService.set_user_language_preference(user_id=1, lang_code='te')
    assert success is True

    # Test retrieval
    pref = I18nService.get_user_language_preference(user_id=1)
    assert pref == 'te'

    # Switch to Hindi
    I18nService.set_user_language_preference(user_id=1, lang_code='hi')
    assert I18nService.get_user_language_preference(user_id=1) == 'hi'
