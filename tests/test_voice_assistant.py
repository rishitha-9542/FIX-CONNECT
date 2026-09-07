"""
FixConnect - Voice Assistant & Phonetic Triage Service Test Suite
Tests language identification across English, Telugu, and Hindi,
phonetic Soundex hashing, emergency hazard detection, and intent classification.
"""

import pytest
from backend.services.voice_assistant_service import (
    TeluguPhoneticSoundex,
    HindiPhoneticSoundex,
    VoiceAssistantService,
    voice_assistant_service
)


class TestVoiceAssistantService:

    @pytest.fixture
    def service(self):
        return VoiceAssistantService()

    def test_language_detection(self, service):
        assert service.detect_language("AC not cooling properly") == "en"
        assert service.detect_language("నా ఏసీలో చల్లదనం రావట్లేదు") == "te"
        assert service.detect_language("फ्रिज में बर्फ नहीं जम रही है") == "hi"

    def test_telugu_soundex_encoding(self):
        # Telugu phonetic token encoding
        hash_ac = TeluguPhoneticSoundex.encode("ఏసీ")
        assert len(hash_ac) == 4
        assert hash_ac[0] == "ఏ"

        hash_fridge = TeluguPhoneticSoundex.encode("ఫ్రిజ్")
        assert len(hash_fridge) == 4
        assert hash_fridge[0] == "ఫ"

    def test_hindi_soundex_encoding(self):
        hash_fridge = HindiPhoneticSoundex.encode("फ्रिज")
        assert len(hash_fridge) == 4
        assert hash_fridge[0] == "फ"

        hash_cool = HindiPhoneticSoundex.encode("कूलिंग")
        assert len(hash_cool) == 4
        assert hash_cool[0] == "क"

    def test_emergency_hazard_detection_english(self, service):
        res = service.scan_for_emergency("There is a burning smell and gas leak near the outdoor compressor", "en")
        assert res is not None
        assert res["is_hazard"] is True
        assert res["hazard_type"] == "GAS_LEAK"
        assert res["priority_level"] == "P0_CRITICAL"

    def test_emergency_hazard_detection_telugu(self, service):
        res = service.scan_for_emergency("పైప్ పగిలింది వరదలా నీరు కారిపోతుంది", "te")
        assert res is not None
        assert res["is_hazard"] is True
        assert res["hazard_type"] == "WATER_FLOODING"

    def test_emergency_hazard_detection_hindi(self, service):
        res = service.scan_for_emergency("एसी से चिंगारी निकल रही है और धुआं आ रहा है", "hi")
        assert res is not None
        assert res["is_hazard"] is True
        assert res["hazard_type"] == "GAS_LEAK"

    def test_appliance_category_extraction(self, service):
        # English
        assert service.extract_appliance_category("I need split ac repair", "en") == "AIR_CONDITIONER"
        assert service.extract_appliance_category("My washing machine drum not spinning", "en") == "WASHING_MACHINE"

        # Telugu
        assert service.extract_appliance_category("మా ఫ్రిజ్ లో ఐస్ గడ్డకట్టట్లేదు", "te") == "REFRIGERATOR"
        assert service.extract_appliance_category("వాటర్ ప్యూరిఫైయర్ ఫిల్టర్ మార్చాలి", "te") == "RO_PURIFIER"

        # Hindi
        assert service.extract_appliance_category("माइक्रोवेव में खाना गर्म नहीं हो रहा", "hi") == "MICROWAVE"
        assert service.extract_appliance_category("टीवी का डिस्प्ले नहीं आ रहा", "hi") == "TELEVISION"

    def test_action_intent_determination(self, service):
        assert service.determine_action_intent("Schedule technician visit tomorrow", "en") == "BOOK_SERVICE"
        assert service.determine_action_intent("టెక్నీషియన్ ఎప్పుడు వస్తారు ట్రాక్ చేయండి", "te") == "CHECK_STATUS"
        assert service.determine_action_intent("वारंटी में दोबारा फ्री विजिट चाहिए", "hi") == "CLAIM_WARRANTY"

    def test_process_voice_transcript_end_to_end(self, service):
        transcript = "మా ఏసీలో చల్లదనం లేదు వెంటనే రిపేర్ చేయాలి"
        res = service.process_voice_transcript(transcript)

        assert res["success"] is True
        assert res["detected_language"] == "te"
        assert res["appliance_category"] == "AIR_CONDITIONER"
        assert res["intent"] == "BOOK_SERVICE"
        assert "గ్రహించాము" in res["spoken_feedback"]

    def test_process_voice_transcript_empty(self, service):
        res = service.process_voice_transcript("   ")
        assert res["success"] is False
        assert "Empty voice transcript" in res["error"]
