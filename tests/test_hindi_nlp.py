"""
FIXCONNECT - Offline Hindi NLP Diagnostic Unit Tests (tests/test_hindi_nlp.py)
Tests Hindi tokenization, stemming, appliance detection, and fault classification.
"""

import pytest
from backend.services.hindi_nlp_engine import HindiNlpEngine


def test_hindi_ac_cooling_failure_symptom():
    query = "एसी चालू है लेकिन कमरा बिल्कुल ठंडा नहीं कर रहा है, बहुत गर्म हवा आ रही है"
    result = HindiNlpEngine.parse_symptom(query)

    assert result["detected_appliance"] == "Air Conditioner"
    assert any(s["symptom_id"] == "NO_COOLING" for s in result["identified_symptoms"])


def test_hindi_washing_machine_drain_issue():
    query = "वाशिंग मशीन से गंदा पानी बाहर नहीं निकल रहा है, ड्रेन पाइप में कुछ अटका है"
    result = HindiNlpEngine.parse_symptom(query)

    assert result["detected_appliance"] == "Washing Machine"
    assert any(s["symptom_id"] == "DRAINAGE_ISSUE" for s in result["identified_symptoms"])


def test_hindi_electrical_hazard_smoke():
    query = "माइक्रोवेव से अचानक धुआं निकल रहा है और जलने की बदबू आ रही है, करंट भी लग रहा है"
    result = HindiNlpEngine.parse_symptom(query)

    assert result["detected_appliance"] == "Microwave"
    assert result["is_emergency_safety_hazard"] is True
    assert result["urgency_rating"] == "CRITICAL"


def test_hindi_stemming():
    assert HindiNlpEngine.stem_token("करता") == "कर"
    assert HindiNlpEngine.stem_token("चलती") == "चल"
