"""
FixConnect - Customer Survey, NPS & Trilingual Sentiment Analytics Service
Provides Net Promoter Score (NPS), Customer Effort Score (CES), and 100% offline
trilingual sentiment lexicon analysis across English, Telugu, and Hindi reviews.
"""

import re
from typing import Dict, List, Any, Optional, Tuple


class CustomerSurveyAnalyticsService:
    """
    Enterprise quality audit and trilingual sentiment mining engine.
    Analyzes customer voice across Telugu, Hindi, and English to detect service
    deficiencies, technician quality, and brand loyalty trends in Andhra Pradesh.
    """

    # Localized Sentiment Lexicons (100% Offline, Zero external dependencies)
    POSITIVE_KEYWORDS = {
        "en": ["excellent", "perfect", "good", "punctual", "clean", "professional", "polite", "quick", "best", "satisfied", "recommend", "great"],
        "te": ["అద్భుతం", "చాలా బాగుంది", "సమయానికి", "శుభ్రంగా", "మంచి", "తృప్తికరంగా", "ధన్యవాదాలు", "ప్రొఫెషనల్", "సూపర్", "సంతోషం"],
        "hi": ["बहुत अच्छा", "उत्कृष्ट", "समय पर", "साफ", "संतुष्ट", "बढ़िया", "शानदार", "मेहनती", "धन्यवाद", "प्रोफेशनल", "तुरंत"]
    }

    NEGATIVE_KEYWORDS = {
        "en": ["worst", "late", "delay", "rude", "dirty", "overcharged", "cheated", "broken", "unprofessional", "waste", "poor", "complaint"],
        "te": ["చెత్త", "ఆలస్యం", "దురుసుగా", "మురికి", "ఎక్కువ డబ్బులు", "మోసం", "పనిచేయట్లేదు", "వేస్ట్", "సరిగ్గా చేయలేదు"],
        "hi": ["बहुत खराब", "देर", "बदतमीज", "गंदा", "ज्यादा पैसे", "धोखा", "बेकार", "काम नहीं किया", "लूट लिया", "घटिया"]
    }

    # Root Cause Diagnostic Taxonomy for Negative Feedback
    DEFICIENCY_CATEGORIES = {
        "TARDINESS": {
            "en": ["late", "delay", "waiting", "hours", "did not arrive"],
            "te": ["ఆలస్యం", "ఎదురుచూపులు", "రాలేదు", "సమయం పాటించలేదు"],
            "hi": ["देरी", "इंतजार", "नहीं आया", "समय खराब"]
        },
        "PRICING_DISPUTE": {
            "en": ["overcharge", "expensive", "hidden fee", "loot", "extra money"],
            "te": ["ఎక్కువ డబ్బులు", "అదనపు ఛార్జీ", "దోపిడీ"],
            "hi": ["ज्यादा पैसे", "लूट", "अतिरिक्त चार्ज", "महंगा"]
        },
        "POOR_WORKMANSHIP": {
            "en": ["not working", "broken again", "incomplete", "no cooling", "leakage again"],
            "te": ["మళ్ళీ పనిచేయట్లేదు", "లీక్ అవుతుంది", "చల్లదనం లేదు", "సరిపోలేదు"],
            "hi": ["फिर खराब हो गया", "काम नहीं कर रहा", "कूलिंग नहीं हुई", "लीकेज"]
        },
        "BEHAVIOR_AND_CLEANLINESS": {
            "en": ["rude", "messy", "dirt", "unpolite", "trash left"],
            "te": ["దురుసుగా", "మురికి చేసారు", "శుభ్రం చేయలేదు"],
            "hi": ["बदतमीजी", "कचरा छोड़ दिया", "गंदगी", "अशिष्ट"]
        }
    }

    def __init__(self):
        self.surveys_db: List[Dict[str, Any]] = []

    def analyze_trilingual_sentiment(self, feedback_text: str) -> Dict[str, Any]:
        """
        Analyzes customer review sentiment score (-1.0 to +1.0) and detects root causes.
        Uses exact offline keyword pattern matching across English, Telugu, and Hindi.
        """
        clean_text = feedback_text.lower().strip()
        if not clean_text:
            return {"sentiment": "NEUTRAL", "polarity_score": 0.0, "detected_deficiencies": []}

        pos_matches = []
        neg_matches = []

        # Count positive matches across all 3 languages
        for lang, words in self.POSITIVE_KEYWORDS.items():
            for w in words:
                if w.lower() in clean_text:
                    pos_matches.append(w)

        # Count negative matches across all 3 languages
        for lang, words in self.NEGATIVE_KEYWORDS.items():
            for w in words:
                if w.lower() in clean_text:
                    neg_matches.append(w)

        total_matches = len(pos_matches) + len(neg_matches)
        if total_matches == 0:
            polarity = 0.0
            sentiment_label = "NEUTRAL"
        else:
            polarity = (len(pos_matches) - len(neg_matches)) / float(total_matches)
            if polarity > 0.15:
                sentiment_label = "POSITIVE"
            elif polarity < -0.15:
                sentiment_label = "NEGATIVE"
            else:
                sentiment_label = "NEUTRAL"

        # Diagnose deficiency categories if negative
        detected_deficiencies = []
        for def_code, lang_map in self.DEFICIENCY_CATEGORIES.items():
            for lang, keywords in lang_map.items():
                for kw in keywords:
                    if kw.lower() in clean_text:
                        if def_code not in detected_deficiencies:
                            detected_deficiencies.append(def_code)
                        break

        return {
            "sentiment": sentiment_label,
            "polarity_score": round(polarity, 2),
            "positive_keywords_found": pos_matches,
            "negative_keywords_found": neg_matches,
            "detected_deficiencies": detected_deficiencies
        }

    def submit_survey(
        self,
        booking_id: int,
        customer_id: int,
        technician_id: int,
        star_rating: int,        # 1 to 5 stars
        nps_score: int,          # 0 to 10 scale
        ces_score: int,          # 1 to 7 scale (Customer Effort Score)
        review_text: str = ""
    ) -> Dict[str, Any]:
        """
        Records a post-service audit survey and triggers automated alerts if dissatisfied.
        """
        sentiment_res = self.analyze_trilingual_sentiment(review_text)

        # NPS Category: 9-10 Promoter, 7-8 Passive, 0-6 Detractor
        if nps_score >= 9:
            nps_category = "PROMOTER"
        elif nps_score >= 7:
            nps_category = "PASSIVE"
        else:
            nps_category = "DETRACTOR"

        requires_supervisor_intervention = (
            star_rating <= 2 or nps_score <= 5 or sentiment_res["sentiment"] == "NEGATIVE"
        )

        survey_record = {
            "booking_id": booking_id,
            "customer_id": customer_id,
            "technician_id": technician_id,
            "star_rating": star_rating,
            "nps_score": nps_score,
            "nps_category": nps_category,
            "ces_score": ces_score,
            "review_text": review_text,
            "sentiment_analysis": sentiment_res,
            "escalate_to_supervisor": requires_supervisor_intervention
        }

        self.surveys_db.append(survey_record)
        return survey_record

    def compute_aggregate_nps_metrics(self) -> Dict[str, Any]:
        """
        Computes platform-wide or regional Net Promoter Score:
        NPS = % Promoters - % Detractors (Range: -100 to +100)
        """
        total = len(self.surveys_db)
        if total == 0:
            return {
                "total_surveys": 0,
                "nps_score": 0.0,
                "average_stars": 5.0,
                "average_ces": 6.0,
                "promoter_percentage": 0.0,
                "detractor_percentage": 0.0
            }

        promoters = sum(1 for s in self.surveys_db if s["nps_category"] == "PROMOTER")
        detractors = sum(1 for s in self.surveys_db if s["nps_category"] == "DETRACTOR")
        passives = sum(1 for s in self.surveys_db if s["nps_category"] == "PASSIVE")

        promoter_pct = (promoters / total) * 100.0
        detractor_pct = (detractors / total) * 100.0
        net_nps = round(promoter_pct - detractor_pct, 1)

        avg_stars = sum(s["star_rating"] for s in self.surveys_db) / total
        avg_ces = sum(s["ces_score"] for s in self.surveys_db) / total

        return {
            "total_surveys": total,
            "nps_score": net_nps,
            "average_stars": round(avg_stars, 2),
            "average_ces": round(avg_ces, 2),
            "promoter_count": promoters,
            "promoter_percentage": round(promoter_pct, 1),
            "passive_count": passives,
            "detractor_count": detractors,
            "detractor_percentage": round(detractor_pct, 1)
        }


# Global singleton instance
customer_survey_service = CustomerSurveyAnalyticsService()
