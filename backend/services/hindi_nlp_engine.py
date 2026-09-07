"""
FIXCONNECT - Offline Hindi NLP & Morphological Diagnostic Engine (backend/services/hindi_nlp_engine.py)
Custom rule-based Natural Language Processing engine for Hindi (हिन्दी) appliance diagnostic inputs.
Specialized for North Indian & conversational Hindi customer queries without requiring any cloud NLP API.

STRICT ZERO EXTERNAL API DEPENDENCY (100% Offline Python Logic).
"""

import re
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass


@dataclass
class HindiTokenAnalysis:
    raw_token: str
    stemmed_root: str
    part_of_speech: str
    semantic_concept: str
    confidence: float


class HindiNlpEngine:
    """Offline rule-based NLP pipeline for Hindi language appliance diagnostics."""

    # 1. Hindi Stopwords & Post-positions (कारक / सहायक क्रिया)
    HINDI_STOPWORDS = {
        "का", "के", "की", "में", "से", "को", "पर", "तक", "ने", "लिए",
        "है", "हैं", "था", "थी", "थे", "रहा", "रही", "रहे", "हो", "हुआ",
        "गया", "गई", "गए", "और", "भी", "तो", "ही", "लेकिन", "मगर", "कृपया"
    }

    # 2. Hindi Appliance Lexicon
    APPLIANCE_MAPPING = {
        "वाशिंग": "Washing Machine",
        "वाशिंगमशीन": "Washing Machine",
        "मशीन": "Washing Machine",
        "फ्रिज": "Refrigerator",
        "रेफ्रिजरेटर": "Refrigerator",
        "फ्रीजर": "Refrigerator",
        "एसी": "Air Conditioner",
        "एयर": "Air Conditioner",
        "कंडीशनर": "Air Conditioner",
        "कूलर": "Air Conditioner",
        "माइक्रोवेव": "Microwave",
        "ओवन": "Microwave",
        "अवन": "Microwave",
        "वाटर": "Water Purifier",
        "प्यूरीफायर": "Water Purifier",
        "फिल्टर": "Water Purifier",
        "आरओ": "Water Purifier",
        "टीवी": "Television",
        "टेलीविजन": "Television",
        "स्क्रीन": "Television",
        "डिस्प्ले": "Television"
    }

    # 3. Hindi Defect & Symptom Taxonomy
    SYMPTOM_TAXONOMY = {
        "NO_COOLING": {
            "keywords": ["ठंडा", "कूलिंग", "बर्फ", "जम", "गर्म", "हवा", "तापमान"],
            "negations": ["नहीं", "ना", "कम", "बंद"],
            "category": "Refrigerator",
            "standard_english": "Not cooling properly or ice not freezing in freezer",
            "urgency": "HIGH"
        },
        "DRAINAGE_ISSUE": {
            "keywords": ["पानी", "निकल", "ड्रेन", "पाइप", "गंदा", "जाम", "अटका"],
            "negations": ["नहीं", "रुक"],
            "category": "Washing Machine",
            "standard_english": "Wastewater not draining out from washing machine",
            "urgency": "HIGH"
        },
        "WATER_LEAKAGE": {
            "keywords": ["टपक", "बह", "लीक", "लीकेज", "फर्श", "गीला"],
            "negations": [],
            "category": "General Appliance",
            "standard_english": "Water leaking or dripping onto floor",
            "urgency": "CRITICAL"
        },
        "LOUD_NOISE": {
            "keywords": ["आवाज", "शोर", "खड़खड़", "कंपन", "हिल", "झटका"],
            "negations": ["ज्यादा", "बहुत", "तेज"],
            "category": "General Appliance",
            "standard_english": "Abnormal loud noise, vibration, or rattling sound",
            "urgency": "MEDIUM"
        },
        "ELECTRICAL_HAZARD": {
            "keywords": ["करंट", "शॉक", "बिजली", "धुआं", "स्पार्क", "जलने", "गंध", "तार"],
            "negations": [],
            "category": "Safety Hazard",
            "standard_english": "Electrical shock, burning smell, smoke, or short circuit sparks",
            "urgency": "CRITICAL_HAZARD"
        },
        "NO_POWER_DEAD": {
            "keywords": ["चालू", "ऑन", "स्टार्ट", "लाइट", "डिस्प्ले", "पावर"],
            "negations": ["नहीं", "बंद", "खराब", "उड़"],
            "category": "General Appliance",
            "standard_english": "Appliance completely dead, will not turn on",
            "urgency": "HIGH"
        }
    }

    # 4. Hindi Verb Suffixes for Lemmatization
    HINDI_SUFFIXES = [
        "रहा", "रही", "रहे", "ता", "ती", "ते", "या", "यी", "ये",
        "कर", "के", "ना", "ने", "नी", "एगा", "एगी", "एंगे"
    ]

    @classmethod
    def stem_token(cls, token: str) -> str:
        """Stems Hindi inflected verb forms to root lemma."""
        clean = token.strip()
        for suffix in sorted(cls.HINDI_SUFFIXES, key=len, reverse=True):
            if clean.endswith(suffix) and len(clean) > len(suffix) + 1:
                return clean[:-len(suffix)]
        return clean

    @classmethod
    def normalize_text(cls, text: str) -> str:
        """Normalizes Devanagari text, removes nuktas and punctuation."""
        # Replace nuktas
        t = text.replace('क़', 'क').replace('ख़', 'ख').replace('ग़', 'ग').replace('ज़', 'ज').replace('फ़', 'फ')
        # Normalize whitespace
        t = re.sub(r'[\s,.;:!?।]+', ' ', t)
        return t.strip()

    @classmethod
    def parse_symptom(cls, text: str) -> Dict[str, Any]:
        """
        Full offline NLP parse of Hindi diagnostic input.
        Detects appliance, identified faults, urgency tier, and English translation.
        """
        normalized = cls.normalize_text(text)
        tokens = normalized.split()

        detected_appliance = None
        matched_symptoms = []
        highest_urgency = "NORMAL"

        # 1. Detect appliance
        if "वाशिंग मशीन" in normalized or "वाशिंगमशीन" in normalized or "कपड़े धोने" in normalized:
            detected_appliance = "Washing Machine"
        elif "एसी" in normalized or "एयर कंडीशनर" in normalized:
            detected_appliance = "Air Conditioner"
        elif "माइक्रोवेव" in normalized or "ओवन" in normalized:
            detected_appliance = "Microwave"
        elif "वाटर प्यूरीफायर" in normalized or "आरओ" in normalized:
            detected_appliance = "Water Purifier"
        elif "फ्रिज" in normalized or "रेफ्रिजरेटर" in normalized or "फ्रीजर" in normalized:
            detected_appliance = "Refrigerator"
        elif "टीवी" in normalized or "टेलीविजन" in normalized:
            detected_appliance = "Television"
        else:
            for t in tokens:
                stemmed = cls.stem_token(t)
                if t in cls.APPLIANCE_MAPPING:
                    detected_appliance = cls.APPLIANCE_MAPPING[t]
                    break
                elif stemmed in cls.APPLIANCE_MAPPING:
                    detected_appliance = cls.APPLIANCE_MAPPING[stemmed]
                    break

        # 2. Match symptoms
        for sym_id, sym_info in cls.SYMPTOM_TAXONOMY.items():
            kw_match = any(kw in normalized for kw in sym_info["keywords"])
            if kw_match:
                # Check for negations if required
                confidence = 0.70
                if sym_info["negations"]:
                    has_neg = any(neg in normalized for neg in sym_info["negations"])
                    if has_neg:
                        confidence = 0.90
                    else:
                        confidence = 0.50

                matched_symptoms.append({
                    "symptom_id": sym_id,
                    "confidence": confidence,
                    "standard_description": sym_info["standard_english"],
                    "urgency": sym_info["urgency"]
                })

                if sym_info["urgency"] in ["CRITICAL", "CRITICAL_HAZARD"]:
                    highest_urgency = "CRITICAL"
                elif sym_info["urgency"] == "HIGH" and highest_urgency != "CRITICAL":
                    highest_urgency = "HIGH"

        # Default appliance inference
        if not detected_appliance and matched_symptoms:
            prime = matched_symptoms[0]["symptom_id"]
            if prime == "NO_COOLING":
                detected_appliance = "Refrigerator"
            elif prime == "DRAINAGE_ISSUE":
                detected_appliance = "Washing Machine"

        return {
            "original_hindi_text": text,
            "normalized_text": normalized,
            "detected_appliance": detected_appliance or "General Appliance",
            "identified_symptoms": matched_symptoms,
            "urgency_rating": highest_urgency,
            "is_emergency_safety_hazard": highest_urgency == "CRITICAL",
            "tokens_count": len(tokens),
            "offline_engine_version": "1.0-HINDI-RULE-BASE"
        }
