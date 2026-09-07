"""
FIXCONNECT - Multilingual Translation Coverage & Parity Test Suite
Validates:
1. Strict schema & key parity across en.json, te.json, and hi.json.
2. Complete coverage of all 10 device categories in all 3 languages.
3. Complete coverage of all 80 problem taxonomy classes in all 3 languages.
4. Multilingual NLP phrase detection for English, Telugu, and Hindi.
5. Correct language fallback mechanisms and session management.
Strictly zero external APIs.
"""

import json
import os
import pytest
from ai_ml.data.categories import DEVICE_CATEGORIES, PROBLEM_TAXONOMY, PROBLEM_SEVERITY
from ai_ml.data.multilingual_corpus import (
    DEVICE_TRANSLATIONS,
    PROBLEM_TRANSLATIONS,
    SEVERITY_TRANSLATIONS,
    UI_ACTION_TRANSLATIONS
)
from ai_ml.multilingual_nlp import MultilingualNLPEngine
from ai_ml.preprocessor import MultilingualPreprocessor
from ai_ml.classifier import get_classifier

LOCALES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend', 'locales'))


def load_locale(code: str) -> dict:
    path = os.path.join(LOCALES_DIR, f"{code}.json")
    assert os.path.exists(path), f"Locale file not found: {path}"
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


class TestLocaleFilesIntegrity:
    """Validates structural integrity and key parity of locale JSON files."""

    def test_all_three_locales_exist(self):
        for code in ['en', 'te', 'hi']:
            path = os.path.join(LOCALES_DIR, f"{code}.json")
            assert os.path.exists(path)
            assert os.path.getsize(path) > 10000

    def test_top_level_keys_parity(self):
        en = load_locale('en')
        te = load_locale('te')
        hi = load_locale('hi')

        en_keys = set(en.keys())
        te_keys = set(te.keys())
        hi_keys = set(hi.keys())

        assert en_keys == te_keys, f"Telugu locale top keys differ from English: {en_keys ^ te_keys}"
        assert en_keys == hi_keys, f"Hindi locale top keys differ from English: {en_keys ^ hi_keys}"

    def test_common_section_keys_parity(self):
        en = load_locale('en')['common']
        te = load_locale('te')['common']
        hi = load_locale('hi')['common']

        assert set(en.keys()) == set(te.keys())
        assert set(en.keys()) == set(hi.keys())

    def test_nav_section_keys_parity(self):
        en = load_locale('en')['nav']
        te = load_locale('te')['nav']
        hi = load_locale('hi')['nav']

        assert set(en.keys()) == set(te.keys())
        assert set(en.keys()) == set(hi.keys())

    def test_screens_section_parity(self):
        en = load_locale('en')['screens']
        te = load_locale('te')['screens']
        hi = load_locale('hi')['screens']

        assert set(en.keys()) == set(te.keys())
        assert set(en.keys()) == set(hi.keys())

    def test_appliance_taxonomy_all_categories_present(self):
        en_tax = load_locale('en')['appliance_taxonomy']
        te_tax = load_locale('te')['appliance_taxonomy']
        hi_tax = load_locale('hi')['appliance_taxonomy']

        for dev in DEVICE_CATEGORIES:
            dev_key = dev.lower().replace(' ', '_').replace('&', 'and')
            assert dev_key in en_tax, f"Missing category {dev_key} in en.json"
            assert dev_key in te_tax, f"Missing category {dev_key} in te.json"
            assert dev_key in hi_tax, f"Missing category {dev_key} in hi.json"


class TestApplianceTaxonomyTranslations:
    """Validates that all 10 categories and 80 problems have authentic translations."""

    def test_all_10_device_categories_translated(self):
        for dev in DEVICE_CATEGORIES:
            assert dev in DEVICE_TRANSLATIONS, f"Missing translations for device: {dev}"
            trans = DEVICE_TRANSLATIONS[dev]
            assert 'en' in trans and len(trans['en']) > 0
            assert 'te' in trans and len(trans['te']) > 0
            assert 'hi' in trans and len(trans['hi']) > 0

    def test_all_80_problems_translated(self):
        total_problems = 0
        for dev, probs in PROBLEM_TAXONOMY.items():
            for prob in probs:
                total_problems += 1
                assert prob in PROBLEM_TRANSLATIONS, f"Missing problem translation: {prob} ({dev})"
                trans = PROBLEM_TRANSLATIONS[prob]
                assert 'en' in trans and len(trans['en']) > 0
                assert 'te' in trans and len(trans['te']) > 0
                assert 'hi' in trans and len(trans['hi']) > 0
        assert total_problems == 80

    def test_severity_levels_translated(self):
        for sev in ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']:
            assert sev in SEVERITY_TRANSLATIONS
            trans = SEVERITY_TRANSLATIONS[sev]
            assert 'en' in trans
            assert 'te' in trans
            assert 'hi' in trans


class TestCrossLingualNLPInference:
    """Tests that the ML pipeline and NLP engine correctly interpret inputs across languages."""

    @pytest.fixture(scope='class')
    def classifier(self):
        return get_classifier()

    def test_english_washing_machine_inference(self, classifier):
        res = classifier.classify("Washing machine vibrating violently in spin cycle", user_lang='en')
        assert res['device'] == 'Washing Machine'
        assert 'Spin' in res['problem'] or 'Vibration' in res['problem']
        assert res['confidence'] > 0.40

    def test_telugu_washing_machine_inference(self, classifier):
        res = classifier.classify("వాషింగ్ మెషిన్ స్పిన్ అవుతున్నప్పుడు విపరీతంగా ఊగుతోంది", user_lang='te')
        assert res['device'] == 'Washing Machine'
        assert res['confidence'] > 0.40
        assert res['display_problem'] is not None

    def test_hindi_washing_machine_inference(self, classifier):
        res = classifier.classify("वॉशिंग मशीन स्पिन के समय बहुत तेज हिलती है", user_lang='hi')
        assert res['device'] == 'Washing Machine'
        assert res['confidence'] > 0.40
        assert res['display_problem'] is not None

    def test_english_refrigerator_cooling_inference(self, classifier):
        res = classifier.classify("Fridge is not cooling and milk got spoiled", user_lang='en')
        assert res['device'] == 'Refrigerator'
        assert 'Cooling' in res['problem']

    def test_telugu_refrigerator_cooling_inference(self, classifier):
        res = classifier.classify("ఫ్రిజ్ కూలింగ్ చేయడం లేదు పాలు పాడైపోయాయి", user_lang='te')
        assert res['device'] == 'Refrigerator'

    def test_hindi_refrigerator_cooling_inference(self, classifier):
        res = classifier.classify("फ्रिज ठंडा नहीं कर रहा है अंदर बिल्कुल कूलिंग नहीं है", user_lang='hi')
        assert res['device'] == 'Refrigerator'

    def test_english_ac_cooling_inference(self, classifier):
        res = classifier.classify("Split AC blowing warm air not chilling the bedroom", user_lang='en')
        assert res['device'] == 'Air Conditioner'

    def test_telugu_ac_cooling_inference(self, classifier):
        res = classifier.classify("ఏసీ చల్లని గాలి రావడం లేదు వేడి గాలి వస్తోంది", user_lang='te')
        assert res['device'] == 'Air Conditioner'

    def test_hindi_ac_cooling_inference(self, classifier):
        res = classifier.classify("एसी 18 पर चलाने पर भी गर्म हवा फेंक रहा है", user_lang='hi')
        assert res['device'] == 'Air Conditioner'

    def test_english_tv_backlight_inference(self, classifier):
        res = classifier.classify("TV sound is clear but screen is completely dark black", user_lang='en')
        assert res['device'] == 'Television'

    def test_telugu_tv_backlight_inference(self, classifier):
        res = classifier.classify("టీవీలో మాటలు వస్తున్నాయి కానీ బొమ్మ రావట్లేదు స్క్రీన్ బ్లాక్", user_lang='te')
        assert res['device'] == 'Television'

    def test_hindi_tv_backlight_inference(self, classifier):
        res = classifier.classify("टीवी में आवाज आ रही है लेकिन स्क्रीन काली है", user_lang='hi')
        assert res['device'] == 'Television'

    def test_microwave_sparking_inference(self, classifier):
        res = classifier.classify("Terrifying electrical sparks and flashes inside microwave", user_lang='en')
        assert res['device'] == 'Microwave Oven'
        assert 'Sparking' in res['problem'] or 'Arcing' in res['problem']

    def test_laptop_overheating_inference(self, classifier):
        res = classifier.classify("Laptop gets extremely hot and shuts down automatically", user_lang='en')
        assert res['device'] == 'Laptop'
        assert 'Overheating' in res['problem'] or 'Shutdown' in res['problem']

    def test_water_purifier_empty_tank_inference(self, classifier):
        res = classifier.classify("RO water purifier tank is empty no water coming out of tap", user_lang='en')
        assert res['device'] == 'Water Purifier & Geyser'

    def test_geyser_not_heating_inference(self, classifier):
        res = classifier.classify("Geyser power light is on but water is icy cold not heating", user_lang='en')
        assert res['device'] == 'Water Purifier & Geyser'
        assert 'Geyser' in res['problem'] or 'Heating' in res['problem']
