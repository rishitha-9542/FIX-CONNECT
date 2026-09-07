"""
FixConnect - Hindi Appliance NLP Corpus & Devanagari Lexical Test Suite
Tests Devanagari lexical lookup, Levenshtein distance, fuzzy matching,
and Hindi customer complaint parsing.
"""

import pytest
from backend.services.hindi_corpus_service import (
    HindiCorpusService,
    hindi_corpus_service
)


class TestHindiCorpusService:

    @pytest.fixture
    def service(self):
        return HindiCorpusService()

    def test_levenshtein_distance_hindi(self, service):
        assert service.compute_levenshtein_distance("फ्रिज", "फ्रिज") == 0
        assert service.compute_levenshtein_distance("कूलिंग", "कूलिंग") == 0
        assert service.compute_levenshtein_distance("फ्रिज", "फ्रीज") == 1

    def test_fuzzy_match_lexicon_exact(self, service):
        res = service.fuzzy_match_lexicon("कंप्रेसर")
        assert res is not None
        assert res["exact"] is True
        assert res["category"] == "AIR_CONDITIONER"

    def test_fuzzy_match_lexicon_fuzzy(self, service):
        res = service.fuzzy_match_lexicon("कंप्रेस", max_dist=1)
        assert res is not None
        assert res["category"] == "AIR_CONDITIONER"

    def test_analyze_hindi_complaint_ac(self, service):
        text = "एसी ठंडा नहीं कर रहा है गैस खत्म हो गई"
        res = service.analyze_hindi_complaint(text)
        assert res["primary_appliance_category"] == "AIR_CONDITIONER"
        assert len(res["symptoms_found"]) > 0

    def test_analyze_hindi_complaint_refrigerator(self, service):
        text = "फ्रिज में बर्फ नहीं जम रही है नीचे ठंडा नहीं हो रहा"
        res = service.analyze_hindi_complaint(text)
        assert res["primary_appliance_category"] == "REFRIGERATOR"
        assert res["primary_fault_code"] in ("DEFROST_FAILURE", "FAN_MOTOR_BLOCKED")

    def test_analyze_hindi_complaint_washing_machine(self, service):
        text = "वाशिंग मशीन का ड्रम नहीं घूम रहा है और पानी बाहर नहीं निकल रहा"
        res = service.analyze_hindi_complaint(text)
        assert res["primary_appliance_category"] == "WASHING_MACHINE"
