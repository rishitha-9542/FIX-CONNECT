"""
FIXCONNECT - Test Suite: Local AI Problem Classification
Validates local Scikit-Learn ML classifier, confidence estimation,
severity mapping, required skill extraction, and explainability.
Zero external AI APIs.
"""

import pytest
from ai_ml.classifier import get_classifier, LocalApplianceClassifier


@pytest.fixture(scope="module")
def classifier():
    return get_classifier()


def test_classifier_initialization(classifier):
    """Ensures local classifier loads and pipeline is initialized."""
    assert classifier is not None
    assert classifier.is_loaded is True
    assert classifier.problem_pipeline is not None
    assert classifier.device_pipeline is not None


def test_standard_washing_machine_diagnosis(classifier):
    """Tests diagnosis of classic washing machine water inlet problem."""
    text = "My washing machine is ON but water is not coming inside."
    res = classifier.classify(text, user_lang='en')

    assert res['device'] == 'Washing Machine'
    assert res['problem'] == 'Water Inlet Problem'
    assert res['severity'] in ['MEDIUM', 'HIGH']
    assert res['confidence'] >= 0.50
    assert len(res['required_skills']) > 0
    assert any('Washing Machine' in s or 'Inlet' in s for s in res['required_skills'])
    assert len(res['possible_causes']) > 0
    assert len(res['suggested_solutions']) > 0
    assert 'Water' in res['explanation'] or 'symptom' in res['explanation']


def test_standard_refrigerator_cooling_diagnosis(classifier):
    """Tests diagnosis of refrigerator cooling failure."""
    text = "Fridge compressor running but no cooling inside, food spoiling."
    res = classifier.classify(text, user_lang='en')

    assert res['device'] == 'Refrigerator'
    assert res['problem'] == 'No Cooling / Warm Cabin'
    assert res['severity'] in ['MEDIUM', 'HIGH']
    assert len(res['possible_causes']) >= 2


def test_standard_air_conditioner_diagnosis(classifier):
    """Tests diagnosis of AC blowing warm air."""
    text = "AC is running but not cooling, blowing warm air into bedroom."
    res = classifier.classify(text, user_lang='en')

    assert res['device'] == 'Air Conditioner'
    assert 'Cooling' in res['problem'] or 'Air' in res['problem']
    assert res['severity'] in ['MEDIUM', 'HIGH']


def test_standard_television_black_screen_diagnosis(classifier):
    """Tests television black screen with sound working."""
    text = "TV display is black but sound and audio are working perfectly."
    res = classifier.classify(text, user_lang='en')

    assert res['device'] == 'Television'
    assert 'Black Screen' in res['problem']
    assert any('Backlight' in s or 'Panel' in s or 'TV' in s for s in res['required_skills'])


def test_short_description_query(classifier):
    """Tests short, concise symptom descriptions."""
    text = "no cooling"
    res = classifier.classify(text, user_lang='en')

    assert res['problem'] in ['No Cooling / Warm Cabin', 'AC Not Cooling / Warm Air']
    assert res['confidence'] > 0.35


def test_misspelling_and_typos(classifier):
    """Tests resilience against typos and phonetic misspellings."""
    text = "whasing mashine watter not entering in drumm"
    res = classifier.classify(text, user_lang='en')

    assert res['device'] == 'Washing Machine'
    assert 'Water' in res['problem'] or 'Inlet' in res['problem']


def test_unknown_gibberish_low_confidence(classifier):
    """Tests that unrecognizable gibberish flags low confidence."""
    text = "xyzabc qwerty 992812 zzzzz"
    res = classifier.classify(text, user_lang='en')

    assert res['confidence'] < 0.60
    assert res['is_low_confidence'] is True
    assert "low" in res['confidence_status'].lower()


def test_empty_input_handling(classifier):
    """Tests handling of empty or blank string input."""
    res = classifier.classify("", user_lang='en')

    assert res['confidence'] == 0.0
    assert res['is_low_confidence'] is True
    assert res['device'] == 'Unknown'


def test_confidence_cap_never_claims_one_hundred_percent(classifier):
    """Ensures model never falsely claims 100% certainty."""
    text = "My washing machine is ON but water is not coming inside."
    res = classifier.classify(text, user_lang='en')

    assert res['confidence'] < 1.0
    assert res['confidence'] <= 0.96
