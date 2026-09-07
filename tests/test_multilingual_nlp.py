"""
FIXCONNECT - Test Suite: Multilingual NLP & Cross-Lingual Translation
Validates local script detection, Telugu/Hindi tokenization, symptom matching,
and localized diagnostic response formatting.
Zero external translation APIs.
"""

from ai_ml.preprocessor import MultilingualPreprocessor
from ai_ml.multilingual_nlp import MultilingualNLPEngine
from ai_ml.classifier import get_classifier


def test_script_detection_english():
    assert MultilingualPreprocessor.detect_language("My AC is not cooling") == "en"
    assert MultilingualPreprocessor.detect_language("Washing machine water problem") == "en"


def test_script_detection_telugu():
    assert MultilingualPreprocessor.detect_language("ఏసీ చల్లగా చేయడం లేదు") == "te"
    assert MultilingualPreprocessor.detect_language("వాషింగ్ మెషిన్ లో నీళ్లు రావడం లేదు") == "te"
    assert MultilingualPreprocessor.detect_language("ఫ్రిజ్ కూలింగ్ సమస్య") == "te"


def test_script_detection_hindi():
    assert MultilingualPreprocessor.detect_language("एसी ठंडा नहीं कर रहा है") == "hi"
    assert MultilingualPreprocessor.detect_language("वॉशिंग मशीन में पानी नहीं आ रहा") == "hi"
    assert MultilingualPreprocessor.detect_language("फ्रिज में कूलिंग नहीं हो रही") == "hi"


def test_telugu_problem_classification():
    """Tests Telugu natural language input diagnosis."""
    classifier = get_classifier()
    text = "వాషింగ్ మెషిన్ ఆన్ అయింది కానీ నీళ్లు రావడం లేదు"
    res = classifier.classify(text, user_lang='te')

    assert res['device'] == 'Washing Machine'
    assert 'Water' in res['problem'] or 'Inlet' in res['problem']
    assert res['detected_language'] == 'te'
    assert len(res['display_problem']) > 0
    assert 'నీటి' in res['display_problem'] or 'వాటర్' in res['display_problem'] or 'నీళ్లు' in res['display_problem']


def test_hindi_problem_classification():
    """Tests Hindi natural language input diagnosis."""
    classifier = get_classifier()
    text = "एसी चालू है लेकिन ठंडा नहीं कर रहा है गर्म हवा आ रही है"
    res = classifier.classify(text, user_lang='hi')

    assert res['device'] == 'Air Conditioner'
    assert 'Cooling' in res['problem'] or 'Air' in res['problem']
    assert res['detected_language'] == 'hi'
    assert len(res['display_problem']) > 0
    assert 'एसी' in res['display_problem'] or 'ठंडा' in res['display_problem'] or 'हवा' in res['display_problem']


def test_mixed_code_switching_input():
    """Tests mixed language inputs (Hinglish / Tenglish)."""
    classifier = get_classifier()
    text = "Mera washing machine pani nahi le raha hai"
    res = classifier.classify(text, user_lang='hi')

    assert res['device'] == 'Washing Machine'
    assert 'Water' in res['problem'] or 'Inlet' in res['problem']


def test_multilingual_symptom_phrase_matching():
    """Validates phrase matching dictionary for Telugu and Hindi."""
    matches_te = MultilingualNLPEngine.match_multilingual_symptoms("ఫ్రిజ్ కూలింగ్ అవ్వడం లేదు")
    assert len(matches_te) > 0
    assert matches_te[0][0] == "No Cooling / Warm Cabin"

    matches_hi = MultilingualNLPEngine.match_multilingual_symptoms("वॉशिंग मशीन में पानी नहीं आ रहा")
    assert len(matches_hi) > 0
    assert matches_hi[0][0] == "Water Inlet Problem"
