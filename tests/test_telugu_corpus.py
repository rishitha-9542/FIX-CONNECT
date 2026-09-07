"""
FixConnect - Telugu Appliance NLP Corpus & Phonetic Indexing Test Suite
Tests Telugu lexical lookup, Sandhi compound segmentation, Levenshtein fuzzy matching,
and customer complaint analysis for Coastal Andhra dialect.
"""

import pytest
from backend.services.telugu_corpus_service import (
    TeluguCorpusService,
    telugu_corpus_service
)


class TestTeluguCorpusService:

    @pytest.fixture
    def service(self):
        return TeluguCorpusService()

    def test_segment_sandhi_compounds(self, service):
        tokens = service.segment_sandhi_compounds("మా ఏసీ కూలింగ్అవ్వట్లేదు")
        assert "కూలింగ్" in tokens
        assert "అవ్వట్లేదు" in tokens

    def test_levenshtein_distance(self, service):
        assert service.compute_levenshtein_distance("ఏసీ", "ఏసీ") == 0
        assert service.compute_levenshtein_distance("ఫ్రిజ్", "ఫ్రిజ్") == 0
        assert service.compute_levenshtein_distance("ఫ్రిజ్", "ఫ్రిజ") == 1

    def test_fuzzy_match_lexicon_exact(self, service):
        res = service.fuzzy_match_lexicon("కంప్రెసర్")
        assert res is not None
        assert res["exact"] is True
        assert res["category"] == "AIR_CONDITIONER"

        # 1-character typo (missing virama)
        res = service.fuzzy_match_lexicon("ఫ్రిజ", max_distance=1)
        assert res is not None
        assert res["category"] == "REFRIGERATOR"

    def test_analyze_telugu_complaint_ac_cooling(self, service):
        text = "మా ఏసీలో చల్లదనం లేదు వెంటనే రిపేర్ చేయాలి"
        res = service.analyze_telugu_complaint(text)
        assert res["primary_appliance_category"] == "AIR_CONDITIONER"
        assert res["primary_fault_code"] == "LOW_COOLING_GAS_OR_CAPACITOR"
        assert res["urgency_level"] == "HIGH"
        assert len(res["symptoms_found"]) > 0

    def test_analyze_telugu_complaint_washing_machine(self, service):
        text = "వాషింగ్ మెషిన్ డ్రమ్ తిరగట్లేదు బట్టలు ఉతకట్లేదు"
        res = service.analyze_telugu_complaint(text)
        assert res["primary_appliance_category"] == "WASHING_MACHINE"
        assert res["primary_fault_code"] == "MOTOR_OR_DRIVE_BELT"

    def test_analyze_telugu_complaint_ro_water(self, service):
        text = "మా ఆర్ఓ నీరు చేదుగా ఉంది ఫిల్టర్లు మార్చాలి"
        res = service.analyze_telugu_complaint(text)
        assert res["primary_appliance_category"] == "RO_PURIFIER"
        assert res["primary_fault_code"] == "RO_MEMBRANE_SCALED"
