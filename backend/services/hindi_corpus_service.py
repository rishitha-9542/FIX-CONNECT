"""
FixConnect - Hindi Appliance NLP Corpus & Devanagari Lexical Service
Provides comprehensive 100% offline lexical analysis, phonetic indexing,
fuzzy spelling correction, and triage for Hindi language service complaints.
"""

from typing import Dict, List, Any, Optional, Tuple


class HindiCorpusService:
    """
    Hindi Language Engine for FixConnect customer service requests.
    Enables offline parsing of Devanagari customer inquiries without external cloud APIs.
    """

    HINDI_LEXICON = {
        "एसी": {"en": "Air Conditioner", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "एयर कंडीशनर": {"en": "Air Conditioner", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "ठंडा": {"en": "Cold / Cooling", "category": "AIR_CONDITIONER", "pos": "ADJ"},
        "कूलिंग": {"en": "Cooling", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "गैस": {"en": "Refrigerant Gas", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "कंप्रेसर": {"en": "Compressor", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "कैपेसिटर": {"en": "Capacitor", "category": "AIR_CONDITIONER", "pos": "NOUN"},
        "फ्रिज": {"en": "Refrigerator", "category": "REFRIGERATOR", "pos": "NOUN"},
        "रेफ्रिजरेटर": {"en": "Refrigerator", "category": "REFRIGERATOR", "pos": "NOUN"},
        "बर्फ": {"en": "Ice", "category": "REFRIGERATOR", "pos": "NOUN"},
        "फ्रीजर": {"en": "Freezer", "category": "REFRIGERATOR", "pos": "NOUN"},
        "थर्मोस्टेट": {"en": "Thermostat", "category": "REFRIGERATOR", "pos": "NOUN"},
        "वाशिंग मशीन": {"en": "Washing Machine", "category": "WASHING_MACHINE", "pos": "NOUN"},
        "ड्रम": {"en": "Drum", "category": "WASHING_MACHINE", "pos": "NOUN"},
        "कपड़े": {"en": "Clothes", "category": "WASHING_MACHINE", "pos": "NOUN"},
        "ड्रेन पंप": {"en": "Drain Pump", "category": "WASHING_MACHINE", "pos": "NOUN"},
        "बेयरिंग": {"en": "Bearing", "category": "WASHING_MACHINE", "pos": "NOUN"},
        "आरओ": {"en": "RO Purifier", "category": "RO_PURIFIER", "pos": "NOUN"},
        "वाटर प्यूरीफायर": {"en": "Water Purifier", "category": "RO_PURIFIER", "pos": "NOUN"},
        "फिल्टर": {"en": "Filter", "category": "RO_PURIFIER", "pos": "NOUN"},
        "मेम्ब्रेन": {"en": "Membrane", "category": "RO_PURIFIER", "pos": "NOUN"},
        "टीडीएस": {"en": "TDS", "category": "RO_PURIFIER", "pos": "NOUN"},
        "टीवी": {"en": "Television", "category": "TELEVISION", "pos": "NOUN"},
        "टेलीविजन": {"en": "Television", "category": "TELEVISION", "pos": "NOUN"},
        "डिस्प्ले": {"en": "Display", "category": "TELEVISION", "pos": "NOUN"},
        "स्क्रीन": {"en": "Screen", "category": "TELEVISION", "pos": "NOUN"},
        "माइक्रोवेव": {"en": "Microwave Oven", "category": "MICROWAVE", "pos": "NOUN"},
        "ओवन": {"en": "Oven", "category": "MICROWAVE", "pos": "NOUN"}
    }

    HINDI_SYMPTOMS = {
        "ठंडा नहीं कर रहा": {"category": "AIR_CONDITIONER", "fault": "NO_COOLING", "urgency": "HIGH"},
        "कूलिंग नहीं है": {"category": "AIR_CONDITIONER", "fault": "NO_COOLING", "urgency": "HIGH"},
        "गैस खत्म हो गई": {"category": "AIR_CONDITIONER", "fault": "GAS_LEAKAGE", "urgency": "CRITICAL"},
        "पानी टपक रहा है": {"category": "AIR_CONDITIONER", "fault": "WATER_LEAKAGE", "urgency": "MEDIUM"},
        "बर्फ नहीं जम रही": {"category": "REFRIGERATOR", "fault": "DEFROST_FAILURE", "urgency": "HIGH"},
        "नीचे ठंडा नहीं हो रहा": {"category": "REFRIGERATOR", "fault": "FAN_MOTOR_BLOCKED", "urgency": "MEDIUM"},
        "ड्रम नहीं घूम रहा": {"category": "WASHING_MACHINE", "fault": "MOTOR_BELT_SLIP", "urgency": "HIGH"},
        "पानी बाहर नहीं निकल रहा": {"category": "WASHING_MACHINE", "fault": "DRAIN_PUMP_CHOKED", "urgency": "HIGH"},
        "पानी का स्वाद कड़वा": {"category": "RO_PURIFIER", "fault": "RO_MEMBRANE_CHOKED", "urgency": "MEDIUM"},
        "आवाज आ रही है पर चित्र नहीं": {"category": "TELEVISION", "fault": "LED_BACKLIGHT_DEFECT", "urgency": "LOW"},
        "गर्म नहीं कर रहा": {"category": "MICROWAVE", "fault": "MAGNETRON_DEFECT", "urgency": "LOW"}
    }

    def compute_levenshtein_distance(self, s1: str, s2: str) -> int:
        """Calculates edit distance between two Devanagari Unicode strings."""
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

    def fuzzy_match_lexicon(self, token: str, max_dist: int = 1) -> Optional[Dict[str, Any]]:
        """Fuzzy matches token against Hindi appliance vocabulary."""
        clean = token.strip()
        if clean in self.HINDI_LEXICON:
            res = self.HINDI_LEXICON[clean].copy()
            res["matched_term"] = clean
            res["exact"] = True
            return res

        best_match = None
        min_dist = max_dist + 1

        for term, data in self.HINDI_LEXICON.items():
            d = self.compute_levenshtein_distance(clean, term)
            if d <= max_dist and d < min_dist:
                min_dist = d
                best_match = data.copy()
                best_match["matched_term"] = term
                best_match["exact"] = False

        return best_match

    def analyze_hindi_complaint(self, raw_hindi_text: str) -> Dict[str, Any]:
        """Full text analysis of Hindi customer inquiry."""
        clean = raw_hindi_text.strip()
        tokens = clean.split()

        detected_appliances = set()
        detected_symptoms = []

        for phrase, diag in self.HINDI_SYMPTOMS.items():
            if phrase in clean:
                detected_symptoms.append({
                    "symptom": phrase,
                    "diagnostic": diag
                })
                detected_appliances.add(diag["category"])

        for tok in tokens:
            m = self.fuzzy_match_lexicon(tok)
            if m and m.get("category"):
                detected_appliances.add(m["category"])

        if detected_symptoms:
            cat = detected_symptoms[0]["diagnostic"]["category"]
        elif detected_appliances:
            cat = list(detected_appliances)[0]
        else:
            cat = "HOME_APPLIANCES"

        fault = detected_symptoms[0]["diagnostic"]["fault"] if detected_symptoms else "GENERAL_CHECKUP"
        urg = detected_symptoms[0]["diagnostic"]["urgency"] if detected_symptoms else "MEDIUM"

        return {
            "original_text": clean,
            "primary_appliance_category": cat,
            "primary_fault_code": fault,
            "urgency_level": urg,
            "symptoms_found": detected_symptoms,
            "word_count": len(tokens)
        }


# Global singleton instance
hindi_corpus_service = HindiCorpusService()
