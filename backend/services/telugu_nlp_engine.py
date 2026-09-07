"""
FIXCONNECT - Offline Telugu NLP & Morphological Diagnostic Engine (backend/services/telugu_nlp_engine.py)
Custom rule-based Natural Language Processing engine for Telugu (తెలుగు) language appliance diagnostic inputs.
Specially tuned for Krishna District / Vijayawada colloquialisms, regional vernacular terminology,
and Sandhi morpho-phonological compound word segmentation.

STRICT ZERO EXTERNAL API DEPENDENCY (No Google Translate, No Cloud NLP, 100% Offline Python).
"""

import re
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass


@dataclass
class TeluguTokenAnalysis:
    raw_token: str
    stemmed_root: str
    part_of_speech: str
    semantic_concept: str
    confidence: float


class TeluguNlpEngine:
    """Offline rule-based NLP pipeline for Telugu text analysis."""

    # 1. Stopwords & Conversational Honorifics
    TELUGU_STOPWORDS = {
        "అండి", "గారు", "యొక్క", "లో", "నుంచి", "కి", "కు", "తో", "వల్ల",
        "కదా", "మరియు", "కూడా", "కానీ", "అయితే", "ఎందుకు", "ఎలా", "ఎప్పుడు",
        "ఉంది", "ఉన్నాయి", "లేదు", "రావడం", "పోవడం", "చేయండి", "చూడండి", "ప్లీజ్"
    }

    # 2. Appliance Lexicon
    APPLIANCE_MAPPING = {
        "వాషింగ్": "Washing Machine",
        "వాషింగ్మెషిన్": "Washing Machine",
        "వాషింగ్మెషన్": "Washing Machine",
        "బట్టలు": "Washing Machine",
        "ఉతికే": "Washing Machine",
        "బట్టలమెషిన్": "Washing Machine",
        "ఫ్రిజ్": "Refrigerator",
        "ఫ్రిడ్జ్": "Refrigerator",
        "రిఫ్రిజిరేటర్": "Refrigerator",
        "రిఫ్రిజిరేటరు": "Refrigerator",
        "చల్లబడేది": "Refrigerator",
        "ఏసీ": "Air Conditioner",
        "ఎయిర్": "Air Conditioner",
        "కండీషనర్": "Air Conditioner",
        "ఎసి": "Air Conditioner",
        "కూలర్": "Air Conditioner",
        "మైక్రోవేవ్": "Microwave",
        "ఓవెన్": "Microwave",
        "ఒవెన్": "Microwave",
        "పొయ్యి": "Microwave",
        "వాటర్": "Water Purifier",
        "ప్యూరిఫైయర్": "Water Purifier",
        "ప్యూరిఫైయరు": "Water Purifier",
        "ఫిల్టర్": "Water Purifier",
        "ఫిల్టరు": "Water Purifier",
        "ఆర్వో": "Water Purifier",
        "మంచిన్నీళ్ళు": "Water Purifier",
        "టీవీ": "Television",
        "టెలివిజన్": "Television",
        "స్క్రీన్": "Television",
        "డిస్ప్లే": "Television"
    }

    # 3. Defect & Symptom Semantic Taxonomy
    SYMPTOM_TAXONOMY = {
        "DRAINAGE_FAILURE": {
            "keywords": ["డ్రైనేజ్", "మురుగు", "నీరు", "పోవడంలేదు", "ఆగట్లేదు", "జామ్", "బ్లాక్", "డ్రైన్", "పైపు"],
            "category": "Washing Machine",
            "standard_english": "Wastewater not draining out from washing machine drum",
            "urgency": "HIGH"
        },
        "NO_COOLING": {
            "keywords": ["చల్లబడటంలేదు", "కూలింగ్", "ఐస్", "గడ్డకట్టడంలేదు", "వేడిగా", "వస్తోంది", "చల్లదనం", "లేదు"],
            "category": "Refrigerator",
            "standard_english": "Refrigerator or freezer not cooling properly",
            "urgency": "HIGH"
        },
        "WATER_LEAKAGE": {
            "keywords": ["కారడం", "కారుతోంది", "లీక్", "లీకేజీ", "నీళ్ళు", "క్రింద", "నేలమీద"],
            "category": "General Appliance",
            "standard_english": "Water leaking from bottom or internal pipes onto floor",
            "urgency": "CRITICAL"
        },
        "EXCESSIVE_NOISE": {
            "keywords": ["శబ్దం", "మోత", "దడదడ", "ఘోరంగా", "వైబ్రేషన్", "వణుకుతోంది", "సౌండ్", "శబ్దాలు"],
            "category": "General Appliance",
            "standard_english": "Abnormal loud rattling, squealing or vibrating noise",
            "urgency": "MEDIUM"
        },
        "ELECTRICAL_SHOCK": {
            "keywords": ["కరెంట్", "షాక్", "ఎలక్ట్రిక్", "కొడుతోంది", "తీగ", "స్పార్క్", "పొగ", "కాలిపోయిన"],
            "category": "Safety Hazard",
            "standard_english": "Electrical leakage, earth shock, burning odor or sparks",
            "urgency": "CRITICAL_HAZARD"
        },
        "POWER_NO_START": {
            "keywords": ["ఆన్", "కావడంలేదు", "లైట్", "వెలుగుటలేదు", "డెడ్", "స్టార్ట్", "రావట్లేదు", "పవర్"],
            "category": "General Appliance",
            "standard_english": "Appliance completely dead, zero display or indicator lights",
            "urgency": "HIGH"
        }
    }

    # 4. Telugu Suffixes for Morphological Stemming
    TELUGU_VERB_SUFFIXES = [
        "డంలేదు", "టలేదు", "ట్లేదు", "తోంది", "తున్నారు", "సింది",
        "డము", "టం", "డం", "లో", "తో", "కి", "కు", "వలన", "నుండి", "గా"
    ]

    @classmethod
    def stem_token(cls, token: str) -> str:
        """Stems inflected Telugu verb or noun to its approximate root lemma."""
        clean = token.strip()
        for suffix in sorted(cls.TELUGU_VERB_SUFFIXES, key=len, reverse=True):
            if clean.endswith(suffix) and len(clean) > len(suffix) + 1:
                return clean[:-len(suffix)]
        return clean

    @classmethod
    def segment_sandhi_compounds(cls, text: str) -> str:
        """
        Decompounds common colloquial joined Telugu words.
        e.g. నీళ్ళురాలేదు -> నీళ్ళు రాలేదు
        కూలింగ్లేదు -> కూలింగ్ లేదు
        """
        replacements = [
            (r'నీళ్ళురాలేదు', 'నీళ్ళు రాలేదు'),
            (r'నీరుపోవడంలేదు', 'నీరు పోవడం లేదు'),
            (r'కూలింగ్లేదు', 'కూలింగ్ లేదు'),
            (r'స్టార్ట్కావడంలేదు', 'స్టార్ట్ కావడం లేదు'),
            (r'కరెంట్కొడుతోంది', 'కరెంట్ కొడుతోంది'),
            (r'ఆగట్లేదు', 'ఆగడం లేదు'),
            (r'రావట్లేదు', 'రావడం లేదు')
        ]
        res = text
        for pattern, repl in replacements:
            res = re.sub(pattern, repl, res)
        return res

    @classmethod
    def parse_symptom(cls, text: str) -> Dict[str, Any]:
        """
        Full offline NLP parse of Telugu diagnostic symptom text.
        Returns detected appliance category, detected faults, urgency tier,
        and English normalized semantic description.
        """
        segmented = cls.segment_sandhi_compounds(text)
        tokens = [t.strip() for t in re.split(r'[\s,.;:!?]+', segmented) if t.strip()]

        detected_appliance = None
        matched_symptoms = []
        highest_urgency = "NORMAL"
        token_analyses = []

        # 1. Detect appliance
        for t in tokens:
            stemmed = cls.stem_token(t)
            if t in cls.APPLIANCE_MAPPING:
                detected_appliance = cls.APPLIANCE_MAPPING[t]
            elif stemmed in cls.APPLIANCE_MAPPING:
                detected_appliance = cls.APPLIANCE_MAPPING[stemmed]

        # 2. Match symptom categories
        for sym_id, sym_info in cls.SYMPTOM_TAXONOMY.items():
            overlap = 0
            for kw in sym_info["keywords"]:
                for t in tokens:
                    if kw in t or t in kw or kw in cls.stem_token(t):
                        overlap += 1
                        break
            if overlap >= 1:
                matched_symptoms.append({
                    "symptom_id": sym_id,
                    "confidence": min(1.0, 0.45 + (overlap * 0.25)),
                    "standard_description": sym_info["standard_english"],
                    "urgency": sym_info["urgency"]
                })
                if sym_info["urgency"] in ["CRITICAL", "CRITICAL_HAZARD"]:
                    highest_urgency = "CRITICAL"
                elif sym_info["urgency"] == "HIGH" and highest_urgency != "CRITICAL":
                    highest_urgency = "HIGH"

        # Default appliance inference from symptoms if not explicitly named
        if not detected_appliance and matched_symptoms:
            prime = matched_symptoms[0]["symptom_id"]
            if prime == "DRAINAGE_FAILURE":
                detected_appliance = "Washing Machine"
            elif prime == "NO_COOLING":
                detected_appliance = "Refrigerator"

        return {
            "original_telugu_text": text,
            "segmented_text": segmented,
            "detected_appliance": detected_appliance or "General Appliance",
            "identified_symptoms": matched_symptoms,
            "urgency_rating": highest_urgency,
            "is_emergency_safety_hazard": highest_urgency == "CRITICAL",
            "tokens_count": len(tokens),
            "offline_engine_version": "1.0-VMC-TELUGU-RULE-BASE"
        }
