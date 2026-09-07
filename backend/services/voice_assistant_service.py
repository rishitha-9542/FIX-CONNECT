"""
FixConnect - Multilingual Voice Assistant & Phonetic Triage Service
Provides 100% offline acoustic phonetic normalization, intention triage,
and emergency hazard classification across English, Telugu (తెలుగు),
and Hindi (हिंदी) speech transcripts without external cloud APIs.
"""

import re
from typing import Dict, List, Any, Optional, Tuple


class TeluguPhoneticSoundex:
    """
    Phonetic hashing engine tailored for Dravidian Telugu phonology.
    Maps aspirates, retroflexes, and vowel elongation to standardized acoustic tokens.
    """
    # Character phonetic weight classes for Telugu Unicode block (\u0C00 - \u0C7F)
    PHONETIC_GROUPS = {
        '1': ['క', 'ఖ', 'గ', 'ఘ', 'ఙ'],          # Velars
        '2': ['చ', 'ఛ', 'జ', 'ఝ', 'ఞ'],          # Palatals
        '3': ['ట', 'ఠ', 'డ', 'ఢ', 'ణ'],          # Retroflexes
        '4': ['త', 'థ', 'ద', 'ధ', 'న'],          # Dentals
        '5': ['ప', 'ఫ', 'బ', 'భ', 'మ'],          # Labials
        '6': ['య', 'ర', 'ల', 'వ', 'శ', 'ష', 'స', 'హ', 'ళ']  # Liquids / Fricatives
    }

    VOWEL_SIGNS = [
        '\u0C3E', '\u0C3F', '\u0C40', '\u0C41', '\u0C42', '\u0C43', '\u0C44',
        '\u0C46', '\u0C47', '\u0C48', '\u0C4A', '\u0C4B', '\u0C4C', '\u0C4D'
    ]

    @classmethod
    def encode(cls, word: str) -> str:
        """Encodes Telugu token into a 4-character phonetic hash."""
        clean = word.strip()
        if not clean:
            return "T000"
        
        first_char = clean[0]
        encoded = [first_char]

        for char in clean[1:]:
            # Ignore matras / viramas in hashing
            if char in cls.VOWEL_SIGNS:
                continue
            for code, chars in cls.PHONETIC_GROUPS.items():
                if char in chars:
                    if encoded[-1] != code:
                        encoded.append(code)
                    break
        
        digits = [c for c in encoded[1:] if c.isdigit()]
        res = first_char + "".join(digits)
        res = (res + "0000")[:4]
        return res


class HindiPhoneticSoundex:
    """
    Phonetic hashing engine tailored for Indo-Aryan Hindi Devanagari phonology.
    """
    PHONETIC_GROUPS = {
        '1': ['क', 'ख', 'ग', 'घ', 'ङ'],
        '2': ['च', 'छ', 'ज', 'झ', 'ञ'],
        '3': ['ट', 'ठ', 'ड', 'ढ', 'ण', 'ड़', 'ढ़'],
        '4': ['त', 'थ', 'द', 'ध', 'न'],
        '5': ['प', 'फ', 'ब', 'भ', 'म'],
        '6': ['य', 'र', 'ल', 'व', 'श', 'ष', 'स', 'ह', 'ळ']
    }

    MATRAS = [
        '\u093E', '\u093F', '\u0940', '\u0941', '\u0942', '\u0943',
        '\u0947', '\u0948', '\u094B', '\u094C', '\u094D', '\u0902', '\u0903'
    ]

    @classmethod
    def encode(cls, word: str) -> str:
        """Encodes Hindi token into a 4-character phonetic hash."""
        clean = word.strip()
        if not clean:
            return "H000"
        first_char = clean[0]
        encoded = [first_char]

        for char in clean[1:]:
            if char in cls.MATRAS:
                continue
            for code, chars in cls.PHONETIC_GROUPS.items():
                if char in chars:
                    if encoded[-1] != code:
                        encoded.append(code)
                    break
        digits = [c for c in encoded[1:] if c.isdigit()]
        res = first_char + "".join(digits)
        res = (res + "0000")[:4]
        return res


class VoiceAssistantService:
    """
    Offline Multilingual Voice Command Interpreter & Intent Dispatcher.
    Maps raw speech recognition transcripts into structured booking requests,
    service queries, or urgent hazard alerts.
    """

    # High-priority emergency keywords that require instant triage and warning
    EMERGENCY_PATTERNS = {
        "GAS_LEAK": {
            "en": ["gas leak", "smell of gas", "refrigerant hiss", "toxic odor", "sparking"],
            "te": ["గ్యాస్ లీక్", "వాసన", "మంటలు", "స్పార్క్", "కరెంట్ షాక్"],
            "hi": ["गैस लीक", "बदबू", "आग", "चिंगारी", "करंट लग रहा है", "धुआं"]
        },
        "WATER_FLOODING": {
            "en": ["pipe burst", "flooding", "water overflowing", "gushing water"],
            "te": ["పైప్ పగిలింది", "వరద", "నీరు కారిపోతుంది", "నీళ్ళు నిండిపోయాయి"],
            "hi": ["पाइप फट गया", "पानी बह रहा है", "बाढ़ आ गई", "पानी का रिसाव"]
        }
    }

    # Appliance keyword intent mappings
    APPLIANCE_MAPPINGS = {
        "AIR_CONDITIONER": {
            "en": ["ac", "air conditioner", "cooling", "split ac", "inverter ac"],
            "te": ["ఏసీ", "ఎయిర్ కండీషనర్", "చల్లదనం లేదు", "కూలింగ్ అవ్వట్లేదు"],
            "hi": ["एसी", "एयर कंडीशनर", "ठंडा नहीं कर रहा", "कूलिंग"]
        },
        "REFRIGERATOR": {
            "en": ["fridge", "refrigerator", "freezer", "ice maker"],
            "te": ["ఫ్రిజ్", "రిఫ్రిజిరేటర్", "ఐస్ గడ్డకట్టట్లేదు"],
            "hi": ["फ्रिज", "रेफ्रिजरेटर", "बर्फ नहीं जम रही"]
        },
        "WASHING_MACHINE": {
            "en": ["washing machine", "spin dryer", "drum not spinning", "clothes washer"],
            "te": ["వాషింగ్ మెషిన్", "బట్టల మిషన్", "డ్రమ్ తిరగట్లేదు"],
            "hi": ["वाशिंग मशीन", "कपड़े धोने की मशीन", "ड्रम नहीं घूम रहा"]
        },
        "RO_PURIFIER": {
            "en": ["water purifier", "ro purifier", "filter change", "drinking water filter"],
            "te": ["ఆర్ఓ", "వాటర్ ప్యూరిఫైయర్", "ఫిల్టర్ మార్చాలి", "మంచినీటి మిషన్"],
            "hi": ["आरओ", "वाटर प्यूरीफायर", "फिल्टर बदलना है", "पानी का फिल्टर"]
        },
        "MICROWAVE": {
            "en": ["microwave", "oven", "heating food", "grill oven"],
            "te": ["మైక్రోవేవ్", "ఓవెన్", "వేడి కావట్లేదు"],
            "hi": ["माइक्रोवेव", "ओवन", "खाना गर्म नहीं हो रहा"]
        },
        "TELEVISION": {
            "en": ["tv", "television", "led tv", "smart tv", "display panel", "no picture"],
            "te": ["టీవీ", "టెలివిజన్", "డిస్ప్లే పోయింది", "బొమ్మ రావట్లేదు"],
            "hi": ["टीवी", "टेलीविजन", "डिस्प्ले नहीं आ रहा", "आवाज आ रही है पर चित्र नहीं"]
        }
    }

    # Common voice action intents
    INTENT_ACTIONS = {
        "BOOK_SERVICE": {
            "en": ["book", "schedule", "need repair", "send technician", "technician visit"],
            "te": ["బుక్ చేయండి", "రిపేర్ చేయాలి", "టెక్నీషియన్‌ను పంపండి", "బాగుచేయాలి"],
            "hi": ["बुक करो", "मरम्मत करवानी है", "कारीगर भेजो", "सर्विस चाहिए"]
        },
        "CHECK_STATUS": {
            "en": ["status", "track", "where is technician", "when will tech arrive"],
            "te": ["స్టేటస్", "ఎక్కడ ఉన్నారు", "టెక్నీషియన్ ఎప్పుడు వస్తారు"],
            "hi": ["स्टेटस क्या है", "कारीगर कब आएगा", "ट्रैक करो"]
        },
        "CLAIM_WARRANTY": {
            "en": ["warranty", "repeat problem", "free visit", "revisit", "guarantee"],
            "te": ["వారంటీ", "మళ్ళీ సమస్య వచ్చింది", "ఉచిత విజిట్"],
            "hi": ["वारंटी", "दोबारा खराब हो गया", "फ्री विजिट"]
        }
    }

    def detect_language(self, transcript: str) -> str:
        """
        Infers language based on Unicode character block distributions:
        - Telugu: \u0C00 - \u0C7F
        - Devanagari (Hindi): \u0900 - \u097F
        - Default: 'en'
        """
        te_count = len(re.findall(r'[\u0C00-\u0C7F]', transcript))
        hi_count = len(re.findall(r'[\u0900-\u097F]', transcript))
        total_chars = len(transcript.strip())

        if total_chars == 0:
            return "en"
        if te_count > 0 and te_count >= hi_count:
            return "te"
        if hi_count > 0 and hi_count > te_count:
            return "hi"
        return "en"

    def scan_for_emergency(self, transcript: str, lang: str) -> Optional[Dict[str, Any]]:
        """Scans voice transcript for immediate safety hazards."""
        text = transcript.lower()
        for hazard, patterns in self.EMERGENCY_PATTERNS.items():
            lang_patterns = patterns.get(lang, patterns["en"])
            for phrase in lang_patterns:
                if phrase.lower() in text:
                    return {
                        "is_hazard": True,
                        "hazard_type": hazard,
                        "matched_phrase": phrase,
                        "recommended_action": (
                            "DISCONNECT_MAIN_BREAKER" if hazard == "GAS_LEAK" else "SHUT_OFF_MAIN_VALVE"
                        ),
                        "priority_level": "P0_CRITICAL"
                    }
        return None

    def extract_appliance_category(self, transcript: str, lang: str) -> Optional[str]:
        """Extracts appliance category using multilingual phrase and phonetic matching."""
        text = transcript.lower()
        
        # Sort categories so multi-word categories or specific categories are tested appropriately,
        # and match using word boundary for short tokens like 'ac', 'tv', 'ro'
        for category, mappings in self.APPLIANCE_MAPPINGS.items():
            # Check target language phrases (sorted by length descending)
            lang_phrases = sorted(
                list(set(mappings.get(lang, []) + mappings.get("en", []))),
                key=len,
                reverse=True
            )
            for phrase in lang_phrases:
                p_lower = phrase.lower()
                # For short tokens (<= 3 chars like 'ac', 'tv', 'ro'), require whole word boundary
                if len(p_lower) <= 3:
                    if re.search(r'\b' + re.escape(p_lower) + r'\b', text):
                        return category
                else:
                    if p_lower in text:
                        return category

        # Fallback to Telugu/Hindi phonetic token match
        if lang == "te":
            tokens = text.split()
            encoded_tokens = [TeluguPhoneticSoundex.encode(t) for t in tokens]
            # AC: ఏసీ -> ఏ400, Fridge: ఫ్రిజ్ -> ఫ200
            for enc in encoded_tokens:
                if enc.startswith('ఏ') or enc.startswith('ఎ'):
                    return "AIR_CONDITIONER"
                if enc.startswith('ఫ') or enc.startswith('ర'):
                    return "REFRIGERATOR"
                if enc.startswith('వ'):
                    return "WASHING_MACHINE"
                if enc.startswith('ఆ'):
                    return "RO_PURIFIER"
                if enc.startswith('ట'):
                    return "TELEVISION"
        elif lang == "hi":
            tokens = text.split()
            encoded_tokens = [HindiPhoneticSoundex.encode(t) for t in tokens]
            for enc in encoded_tokens:
                if enc.startswith('ए'):
                    return "AIR_CONDITIONER"
                if enc.startswith('फ') or enc.startswith('र'):
                    return "REFRIGERATOR"
                if enc.startswith('व') or enc.startswith('ध'):
                    return "WASHING_MACHINE"
                if enc.startswith('आ'):
                    return "RO_PURIFIER"
                if enc.startswith('ट'):
                    return "TELEVISION"

        return None

    def determine_action_intent(self, transcript: str, lang: str) -> str:
        """Determines customer action intent: BOOK_SERVICE, CHECK_STATUS, CLAIM_WARRANTY, or GENERAL_QUERY."""
        text = transcript.lower()
        for intent, mappings in self.INTENT_ACTIONS.items():
            phrases = mappings.get(lang, []) + mappings.get("en", [])
            for p in phrases:
                if p.lower() in text:
                    return intent
        return "BOOK_SERVICE"  # Default assumption for customer voice requests

    def process_voice_transcript(self, raw_transcript: str) -> Dict[str, Any]:
        """
        Main processing pipeline for customer voice input.
        Returns language, emergency triage, detected appliance, intent,
        confidence score, and suggested response text.
        """
        clean_text = raw_transcript.strip()
        if not clean_text:
            return {
                "success": False,
                "error": "Empty voice transcript provided",
                "language": "en"
            }

        detected_lang = self.detect_language(clean_text)
        emergency_alert = self.scan_for_emergency(clean_text, detected_lang)
        appliance = self.extract_appliance_category(clean_text, detected_lang)
        intent = self.determine_action_intent(clean_text, detected_lang)

        confidence = 0.85 if appliance else 0.60
        if emergency_alert:
            confidence = 0.99

        # Generate localized response prompt
        response_messages = {
            "en": {
                "P0_CRITICAL": "Emergency alert detected! Please isolate power/water and stay safe. A senior engineer has been prioritized.",
                "BOOK_SERVICE": f"Understood. Starting booking process for your {appliance or 'appliance'}.",
                "CHECK_STATUS": "Retrieving latest tracking status for your active technician visit.",
                "CLAIM_WARRANTY": "Checking 30-day warranty coverage for your previous repair service."
            },
            "te": {
                "P0_CRITICAL": "అత్యవసర హెచ్చరిక! దయచేసి ప్రధాన విద్యుత్/నీటి సరఫరా ఆపండి. సీనియర్ ఇంజనీర్‌ను కేటాయిస్తున్నాము.",
                "BOOK_SERVICE": f"గ్రహించాము. మీ {appliance or 'పరికరానికి'} సర్వీస్ బుకింగ్ ప్రారంభిస్తున్నాము.",
                "CHECK_STATUS": "మీ టెక్నీషియన్ లైవ్ ట్రాకింగ్ వివరాలు తెస్తున్నాము.",
                "CLAIM_WARRANTY": "గత సర్వీస్ కోసం 30-రోజుల ఉచిత వారంటీని తనిఖీ చేస్తున్నాము."
            },
            "hi": {
                "P0_CRITICAL": "आपातकालीन चेतावनी! कृपया मुख्य बिजली/पानी बंद करें। वरिष्ठ इंजीनियर को तुरंत भेजा जा रहा है।",
                "BOOK_SERVICE": f"समझ गया। आपके {appliance or 'उपकरण'} के लिए बुकिंग शुरू की जा रही है।",
                "CHECK_STATUS": "आपके टेक्नीशियन की लाइव लोकेशन चेक की जा रही है।",
                "CLAIM_WARRANTY": "पिछली मरम्मत के लिए 30 दिनों की वारंटी जांची जा रही है।"
            }
        }

        lang_dict = response_messages.get(detected_lang, response_messages["en"])
        if emergency_alert:
            spoken_feedback = lang_dict["P0_CRITICAL"]
        else:
            spoken_feedback = lang_dict.get(intent, lang_dict["BOOK_SERVICE"])

        return {
            "success": True,
            "raw_transcript": clean_text,
            "detected_language": detected_lang,
            "is_emergency": bool(emergency_alert),
            "emergency_details": emergency_alert,
            "appliance_category": appliance,
            "intent": intent,
            "confidence_score": confidence,
            "spoken_feedback": spoken_feedback
        }


# Global singleton instance
voice_assistant_service = VoiceAssistantService()
