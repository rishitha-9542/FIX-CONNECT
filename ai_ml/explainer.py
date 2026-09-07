"""
FIXCONNECT - Explainable AI (XAI) Diagnostic Engine
Extracts symptom keywords from user text and generates clear, transparent explanations
in English, Telugu (తెలుగు), and Hindi (हिन्दी).
Ensures the AI output is not a black box.
"""

from typing import List, Dict, Any
from ai_ml.preprocessor import MultilingualPreprocessor


class DiagnosticExplainer:
    """Generates explainability badges and rationale text for AI diagnoses."""

    @classmethod
    def extract_symptom_tokens(cls, text: str, problem: str) -> List[str]:
        """Identifies key symptom tokens present in user input."""
        cleaned = MultilingualPreprocessor.clean_text(text)
        tokens = MultilingualPreprocessor.tokenize(text, remove_stopwords=True)

        # Common problem cue words
        cues = [
            'water', 'tap', 'leak', 'drain', 'spin', 'noise', 'shaking', 'cooling',
            'warm', 'chill', 'ice', 'frost', 'compressor', 'sound', 'audio', 'picture',
            'screen', 'black', 'light', 'panel', 'heat', 'heating', 'sparks', 'dead',
            'power', 'battery', 'charge', 'fan', 'odor', 'mcb', 'trip', 'jam',
            'paper', 'faded', 'blank', 'flicker', 'shut', 'overheat', 'taste', 'shock'
        ]

        found_cues = [t for t in tokens if t in cues or len(t) > 4]
        return found_cues[:4] if found_cues else tokens[:3]

    @classmethod
    def generate_explanation(
        cls,
        text: str,
        problem: str,
        device: str,
        confidence: float,
        lang: str = 'en'
    ) -> str:
        """
        Generates a transparent, user-friendly explanation in the selected language.
        """
        symptom_tokens = cls.extract_symptom_tokens(text, problem)
        token_str = ", ".join(f"'{t}'" for t in symptom_tokens) if symptom_tokens else f"'{problem}'"

        if lang == 'te':
            if confidence >= 0.75:
                return (
                    f"మీ వివరణలో {token_str} వంటి ముఖ్యమైన లక్షణాలు కనిపించాయి. "
                    f"గతంలో నమోదైన సాంకేతిక డేటా ప్రకారం, ఈ లక్షణాలు సాధారణంగా {device} లోని "
                    f"'{problem}' కు సంబంధించినవిగా వర్గీకరించబడ్డాయి."
                )
            else:
                return (
                    f"మీ వివరణ ఆధారంగా ప్రాథమిక లక్షణాలు గుర్తించబడ్డాయి ({token_str}). "
                    f"ఏఐ ఖచ్చితత్వం మధ్యస్థంగా ఉన్నందున, ఖచ్చితమైన కారణాన్ని నిర్ధారించడానికి టెక్నీషియన్ ప్రత్యక్ష తనిఖీ అవసరం."
                )

        elif lang == 'hi':
            if confidence >= 0.75:
                return (
                    f"आपके विवरण में {token_str} जैसे प्रमुख लक्षण पाए गए हैं। "
                    f"तकनीकी डेटा के विश्लेषण के आधार पर, यह समस्या {device} में "
                    f"'{problem}' से सीधे मेल खाती है।"
                )
            else:
                return (
                    f"आपके विवरण के आधार पर कुछ सामान्य लक्षण मिले हैं ({token_str})। "
                    f"एआई का विश्वास मध्यम है, इसलिए सटीक कारण जानने के लिए तकनीशियन द्वारा निरीक्षण जरूरी है।"
                )

        else:  # Default English
            if confidence >= 0.75:
                return (
                    f"Detected because your description specifically mentions key symptoms {token_str}. "
                    f"Based on historical repair patterns, these symptoms strongly indicate a '{problem}' in your {device}."
                )
            else:
                return (
                    f"Identified using partial symptom cues {token_str}. "
                    f"Because AI confidence is moderate ({int(confidence * 100)}%), a physical doorstep inspection by a certified technician is recommended."
                )
