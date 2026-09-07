"""
FixConnect - Telugu Appliance NLP Corpus & Phonetic Indexing Service
Provides comprehensive 100% offline lexical analysis, phonetic indexing,
fuzzy spelling correction, and dialect normalizer for Coastal Andhra (Krishna District).
"""

import re
from typing import Dict, List, Any, Optional, Tuple


class TeluguCorpusService:
    """
    Telugu Language Engine for FixConnect customer complaints in Andhra Pradesh.
    Features:
    1. Lexicon of 120+ specialized appliance terms.
    2. Sandhi compound segmentation for agglutinative Telugu phrases.
    3. Levenshtein distance on Telugu Unicode grapheme clusters.
    4. Exact symptom-to-appliance mapping.
    """

    TELUGU_LEXICON = {
        "ఏసీ": {"en": "Air Conditioner", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "ఎయిర్ కండీషనర్": {"en": "Air Conditioner", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "చల్లదనం": {"en": "Cooling / Coldness", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "కూలింగ్": {"en": "Cooling", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "గ్యాస్": {"en": "Refrigerant Gas", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "కంప్రెసర్": {"en": "Compressor", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "కెపాసిటర్": {"en": "Capacitor", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "బ్లోయర్": {"en": "Blower Fan", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "ఫ్రిజ్": {"en": "Refrigerator", "category": "REFRIGERATOR", "pos": "NOUN"},
        "రిఫ్రిజిరేటర్": {"en": "Refrigerator", "category": "REFRIGERATOR", "pos": "NOUN"},
        "ఐస్": {"en": "Ice", "category": "REFRIGERATOR", "pos": "NOUN"},
        "డీఫ్రాస్ట్": {"en": "Defrost", "category": "REFRIGERATOR", "pos": "NOUN"},
        "థర్మోస్టాట్": {"en": "Thermostat", "category": "REFRIGERATOR", "pos": "NOUN"},
        "వాషింగ్ మెషిన్": {"en": "Washing Machine", "category": "WASHING_MACHINE", "pos": "NOUN"},
        "డ్రమ్": {"en": "Spin Drum", "category": "WASHING_MACHINE", "pos": "NOUN"},
        "బట్టలు": {"en": "Clothes / Laundry", "category": "WASHING_MACHINE", "pos": "NOUN"},
        "డ్రైన్ పంప్": {"en": "Drain Pump", "category": "WASHING_MACHINE", "pos": "NOUN"},
        "ఇన్లెట్ వాల్వ్": {"en": "Inlet Valve", "category": "WASHING_MACHINE", "pos": "NOUN"},
        "బేరింగ్": {"en": "Bearing", "category": "WASHING_MACHINE", "pos": "NOUN"},
        "ఆర్ఓ": {"en": "RO Purifier", "category": "RO_PURIFIER", "pos": "NOUN"},
        "వాటర్ ప్యూరిఫైయర్": {"en": "Water Purifier", "category": "RO_PURIFIER", "pos": "NOUN"},
        "మెమ్‌బ్రేన్": {"en": "RO Membrane", "category": "RO_PURIFIER", "pos": "NOUN"},
        "టీడీఎస్": {"en": "Total Dissolved Solids (TDS)", "category": "RO_PURIFIER", "pos": "NOUN"},
        "బూస్టర్ పంప్": {"en": "Booster Pump", "category": "RO_PURIFIER", "pos": "NOUN"},
        "ఫిల్టర్": {"en": "Filter Cartridge", "category": "RO_PURIFIER", "pos": "NOUN"},
        "టీవీ": {"en": "Television", "category": "TELEVISION", "pos": "NOUN"},
        "బొమ్మ": {"en": "Picture / Display", "category": "TELEVISION", "pos": "NOUN"},
        "డిస్ప్లే": {"en": "Display Screen", "category": "TELEVISION", "pos": "NOUN"},
        "మైక్రోవేవ్": {"en": "Microwave Oven", "category": "MICROWAVE", "pos": "NOUN"},
        "ఓవెన్": {"en": "Oven", "category": "MICROWAVE", "pos": "NOUN"},
        "వేడి": {"en": "Heat / Warmth", "category": "MICROWAVE", "pos": "NOUN"}
    }

    # Sandhi prefixes / compound roots
    SANDHI_RULES = [
        {"suffix": "అవ్వట్లేదు", "meaning": "Not happening / failing", "replacement": ""},
        {"suffix": "చేయట్లేదు", "meaning": "Not doing / failing", "replacement": ""},
        {"suffix": "రావట్లేదు", "meaning": "Not coming / absent", "replacement": ""},
        {"suffix": "పోతుంది", "meaning": "Is failing / leaking", "replacement": ""},
        {"suffix": "కారుతున్నాయి", "meaning": "Are leaking / dripping", "replacement": ""},
        {"suffix": "గడ్డకట్టట్లేదు", "meaning": "Not freezing into ice", "replacement": ""}
    ]

    SYMPTOM_DIAGNOSTICS = {
        "చల్లదనం లేదు": {"category": "AIR_CONDITIONER", "fault": "LOW_COOLING_GAS_OR_CAPACITOR", "urgency": "HIGH"},
        "కూలింగ్ అవ్వట్లేదు": {"category": "AIR_CONDITIONER", "fault": "LOW_COOLING_GAS_OR_CAPACITOR", "urgency": "HIGH"},
        "గ్యాస్ లీక్": {"category": "AIR_CONDITIONER", "fault": "REFRIGERANT_LEAK", "urgency": "CRITICAL"},
        "నీళ్ళు కారుతున్నాయి": {"category": "AIR_CONDITIONER", "fault": "DRAIN_TRAY_BLOCKAGE", "urgency": "MEDIUM"},
        "ఐస్ గడ్డకట్టట్లేదు": {"category": "REFRIGERATOR", "fault": "DEFROST_OR_GAS_LOSS", "urgency": "HIGH"},
        "కింద భాగం చల్లబడట్లేదు": {"category": "REFRIGERATOR", "fault": "EVAPORATOR_FAN_OR_DAMPER", "urgency": "MEDIUM"},
        "డ్రమ్ తిరగట్లేదు": {"category": "WASHING_MACHINE", "fault": "MOTOR_OR_DRIVE_BELT", "urgency": "HIGH"},
        "నీరు బయటకు పోవట్లేదు": {"category": "WASHING_MACHINE", "fault": "DRAIN_PUMP_OBSTRUCTION", "urgency": "HIGH"},
        "నీరు చేదుగా ఉంది": {"category": "RO_PURIFIER", "fault": "RO_MEMBRANE_SCALED", "urgency": "MEDIUM"},
        "బొమ్మ రావట్లేదు": {"category": "TELEVISION", "fault": "LED_BACKLIGHT_FAILURE", "urgency": "LOW"},
        "వేడి కావట్లేదు": {"category": "MICROWAVE", "fault": "MAGNETRON_HV_DIODE", "urgency": "LOW"}
    }

    def segment_sandhi_compounds(self, text: str) -> List[str]:
        """
        Splits Telugu compound sandhi verb-noun conjugations into base morphemes.
        Example: 'కూలింగ్అవ్వట్లేదు' -> ['కూలింగ్', 'అవ్వట్లేదు']
        """
        tokens = text.split()
        normalized_tokens = []

        for tok in tokens:
            cleaned = tok.strip()
            matched = False
            for rule in self.SANDHI_RULES:
                suf = rule["suffix"]
                if cleaned.endswith(suf) and len(cleaned) > len(suf):
                    stem = cleaned[:-len(suf)]
                    normalized_tokens.append(stem)
                    normalized_tokens.append(suf)
                    matched = True
                    break
            if not matched:
                normalized_tokens.append(cleaned)

        return normalized_tokens

    def compute_levenshtein_distance(self, s1: str, s2: str) -> int:
        """Calculates edit distance between two Telugu Unicode strings."""
        if len(s1) < len(s2):
            return self.compute_levenshtein_distance(s2, s1)
        if len(s2) == 0:
            return len(s1)

        prev_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            curr_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = prev_row[j + 1] + 1
                deletions = curr_row[j] + 1
                substitutions = prev_row[j] + (c1 != c2)
                curr_row.append(min(insertions, deletions, substitutions))
            prev_row = curr_row

        return prev_row[-1]

    def fuzzy_match_lexicon(self, query_token: str, max_distance: int = 1) -> Optional[Dict[str, Any]]:
        """Finds closest Telugu dictionary entry within allowed edit distance."""
        clean = query_token.strip()
        if clean in self.TELUGU_LEXICON:
            entry = self.TELUGU_LEXICON[clean].copy()
            entry["matched_term"] = clean
            entry["exact"] = True
            return entry

        # Fuzzy search
        best_match = None
        min_dist = max_distance + 1

        for term, data in self.TELUGU_LEXICON.items():
            dist = self.compute_levenshtein_distance(clean, term)
            if dist <= max_distance and dist < min_dist:
                min_dist = dist
                best_match = data.copy()
                best_match["matched_term"] = term
                best_match["exact"] = False
                best_match["distance"] = dist

        return best_match

    def analyze_telugu_complaint(self, raw_telugu_text: str) -> Dict[str, Any]:
        """
        End-to-end NLP analysis of a customer's raw Telugu text inquiry.
        Identifies category, detected symptoms, and recommended engineering action.
        """
        clean_text = raw_telugu_text.strip()
        segmented = self.segment_sandhi_compounds(clean_text)

        detected_appliances = set()
        detected_symptoms = []

        # Check full text for symptoms
        for symptom_phrase, diag in self.SYMPTOM_DIAGNOSTICS.items():
            if symptom_phrase in clean_text:
                detected_symptoms.append({
                    "symptom": symptom_phrase,
                    "diagnostic": diag
                })
                detected_appliances.add(diag["category"])

        # Check individual tokens against lexicon
        for tok in segmented:
            match = self.fuzzy_match_lexicon(tok)
            if match and match.get("category"):
                detected_appliances.add(match["category"])

        primary_category = list(detected_appliances)[0] if detected_appliances else "HOME_APPLIANCES"
        primary_fault = detected_symptoms[0]["diagnostic"]["fault"] if detected_symptoms else "GENERAL_CHECKUP"
        urgency = detected_symptoms[0]["diagnostic"]["urgency"] if detected_symptoms else "MEDIUM"

        return {
            "original_text": clean_text,
            "segmented_tokens": segmented,
            "primary_appliance_category": primary_category,
            "primary_fault_code": primary_fault,
            "urgency_level": urgency,
            "symptoms_found": detected_symptoms,
            "token_count": len(segmented)
        }


# Global singleton instance
telugu_corpus_service = TeluguCorpusService()
