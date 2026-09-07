"""
FIXCONNECT - Offline Telugu NLP Diagnostic Unit Tests (tests/test_telugu_nlp.py)
Tests Sandhi decompounding, stemming, appliance extraction, and symptom parsing.
"""

import pytest
from backend.services.telugu_nlp_engine import TeluguNlpEngine


def test_telugu_washing_machine_drainage_symptom():
    query = "వాషింగ్ మెషిన్ లో మురుగు నీరు బయటకు పోవడం లేదు, డ్రైనేజ్ పైపు బ్లాక్ అయింది"
    result = TeluguNlpEngine.parse_symptom(query)

    assert result["detected_appliance"] == "Washing Machine"
    assert len(result["identified_symptoms"]) >= 1
    assert any(s["symptom_id"] == "DRAINAGE_FAILURE" for s in result["identified_symptoms"])
    assert result["urgency_rating"] in ["HIGH", "CRITICAL"]


def test_telugu_refrigerator_cooling_failure():
    query = "ఫ్రిజ్ లో కూలింగ్ రావడంలేదు, పాలు చెడిపోతున్నాయి, ఐస్ గడ్డకట్టడంలేదు"
    result = TeluguNlpEngine.parse_symptom(query)

    assert result["detected_appliance"] == "Refrigerator"
    assert any(s["symptom_id"] == "NO_COOLING" for s in result["identified_symptoms"])


def test_telugu_electrical_shock_emergency_hazard():
    query = "మెషిన్ ముట్టుకుంటే కరెంట్ షాక్ కొడుతోంది, స్పార్క్ వస్తోంది"
    result = TeluguNlpEngine.parse_symptom(query)

    assert result["is_emergency_safety_hazard"] is True
    assert result["urgency_rating"] == "CRITICAL"


def test_telugu_sandhi_decompounding():
    text = "ఫ్రిజ్లోకూలింగ్లేదు మరియు నీళ్ళురాలేదు"
    segmented = TeluguNlpEngine.segment_sandhi_compounds(text)
    assert "కూలింగ్ లేదు" in segmented
    assert "నీళ్ళు రాలేదు" in segmented


def test_telugu_stemming():
    assert TeluguNlpEngine.stem_token("పోవడంలేదు") == "పోవ"
    assert TeluguNlpEngine.stem_token("తిరుగుతోంది") == "తిరుగు"
