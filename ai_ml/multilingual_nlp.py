"""
FIXCONNECT - Multilingual NLP & Cross-Lingual Symptom Normalizer
Bridges Telugu, Hindi, and English diagnostic terminology locally without external APIs.
Maps regional colloquialisms and symptom expressions to canonical diagnostic concepts.
"""

from typing import Dict, List, Set, Tuple
from ai_ml.preprocessor import MultilingualPreprocessor

# Dictionary mapping regional keywords to canonical diagnostic problem tokens
MULTILINGUAL_SYMPTOM_MAP: Dict[str, Dict[str, List[str]]] = {
    'Water Inlet Problem': {
        'en': ['water not entering', 'water not coming', 'not filling', 'tap open no water', 'inlet error', 'no water drum', 'pani nahi aa raha', 'pani nahi le raha', 'pani nahi bhar raha', 'neellu ravadam ledu'],
        'te': ['నీళ్లు రావడం లేదు', 'నీరు రావడం లేదు', 'నీళ్లు నిండటం లేదు', 'ఇన్లెట్ సమస్య', 'ట్యాప్ నీరు రావడం లేదు', 'నీరు తీసుకోవడం లేదు', 'neellu ravadam ledu'],
        'hi': ['पानी नहीं आ रहा', 'पानी नहीं भर रहा', 'पानी अंदर नहीं आ रहा', 'इनलेट बंद', 'नल खुला पानी नहीं', 'पानी नहीं ले रही', 'pani nahi le raha', 'pani nahi aa raha', 'pani nahi bhar raha', 'pani nahi le rahi']
    },
    'Drainage Blockage': {
        'en': ['not draining', 'water not going out', 'drain error', 'drainage blocked', 'water stays inside', 'dirty water inside', 'pani bahar nahi nikal raha', 'drain nahi ho raha'],
        'te': ['నీరు బయటకు పోవడం లేదు', 'మురుగు నీరు', 'డ్రైనేజ్ పైపు', 'డ్రెయిన్ కావడం లేదు', 'నీళ్లు బయటికి వెళ్లట్లేదు', 'neellu bayataku povadam ledu'],
        'hi': ['पानी बाहर नहीं निकल रहा', 'ड्रेन नहीं हो रहा', 'ड्रेनेज जाम', 'गंदा पानी भरा है', 'पानी निकासी रुकावट', 'pani bahar nahi nikal raha', 'drain nahi ho raha']
    },
    'Spin & Vibration Noise': {
        'en': ['loud banging', 'vibrating violently', 'heavy thumping', 'spin noise', 'shaking too much', 'jumping dryer'],
        'te': ['స్పిన్ శబ్దం', 'పెద్దగా శబ్దం', 'విపరీతంగా ఊగుతోంది', 'వైబ్రేషన్', 'డం డం శబ్దం'],
        'hi': ['स्पिन आवाज', 'तेज आवाज', 'बहुत तेज हिलती', 'खड़खड़ाहट', 'कांपती है', 'जोर-जोर से हिल']
    },
    'No Cooling / Warm Cabin': {
        'en': ['not cooling', 'warm cabin', 'cooling failure', 'gas leak', 'milk sour', 'freezer cold fridge warm', 'zero cooling'],
        'te': ['కూలింగ్ అవ్వడం లేదు', 'చల్లదనం లేదు', 'గ్యాస్ అయిపోయింది', 'చల్లగా చేయడం లేదు', 'ఫ్రిజ్ కూలింగ్ సమస్య'],
        'hi': ['ठंडा नहीं कर रहा', 'कूलिंग नहीं हो रही', 'दूध खराब', 'गैस खत्म', 'अंदर कूलिंग नहीं', 'कूलिंग बंद']
    },
    'AC Not Cooling / Warm Air': {
        'en': ['ac not cooling', 'warm air ac', 'blowing warm', 'no chill ac', 'gas leak ac', 'ac 18 degrees warm'],
        'te': ['ఏసీ చల్లని గాలి రావడం లేదు', 'వేడి గాలి వస్తోంది', 'ఏసీ కూలింగ్ అవ్వట్లేదు', 'చల్లటి గాలి లేదు'],
        'hi': ['एसी ठंडा नहीं कर रहा', 'गर्म हवा फेंक रहा', 'कूलिंग नहीं हो रही', 'ठंडी हवा नहीं आ रही', 'गैस खत्म एसी']
    },
    'Black Screen With Audio Working': {
        'en': ['black screen audio working', 'sound working no picture', 'dark screen sound clear', 'backlight dead', 'blank screen audio'],
        'te': ['సౌండ్ వస్తోంది బొమ్మ రావట్లేదు', 'స్క్రీన్ బ్లాక్', 'పిక్చర్ కనిపించడం లేదు', 'డిస్ప్లే నల్లగా అయిపోయింది', 'మాటలు వస్తున్నాయి బొమ్మ లేదు'],
        'hi': ['आवाज आ रही है स्क्रीन काली', 'पिक्चर नहीं आ रही साउंड आ रहा', 'डिस्प्ले गायब आवाज चालू', 'स्क्रीन काली आवाज साफ']
    },
    'Microwave Runs But Not Heating': {
        'en': ['microwave not heating', 'plate spins food cold', 'magnetron dead', 'zero heat microwave', 'timer runs no heat'],
        'te': ['ఆహారం వేడెక్కట్లేదు', 'వేడి పుట్టడం లేదు', 'ప్లేట్ తిరుగుతోంది వేడి లేదు', 'హీట్ అవ్వడం లేదు'],
        'hi': ['खाना गर्म नहीं हो रहा', 'हीटिंग बिल्कुल नहीं', 'प्लेट घूम रही है खाना ठंडा', 'गर्म नहीं करता']
    },
    'Sparking / Arcing Inside Cavity': {
        'en': ['sparks inside microwave', 'arcing cavity', 'flames microwave', 'mica sparking', 'crackling lightning inside'],
        'te': ['మంటలు మరియు స్పార్క్స్', 'మెరుపులు వచ్చి శబ్దం', 'స్పార్కింగ్ మైక్రోవేవ్'],
        'hi': ['चिंगारियां निकल रही', 'आग निकल रही है', 'स्पार्किंग होती है', 'पटाखे जैसी आवाज']
    },
    'Laptop Not Powering On / Dead': {
        'en': ['laptop dead', 'laptop not powering on', 'won\'t turn on laptop', 'no led light laptop', 'charger connected no response'],
        'te': ['ల్యాప్‌టాప్ ఆన్ కావడం లేదు', 'పూర్తిగా డెడ్', 'లైట్ వెలగడం లేదు', 'ల్యాప్‌టాప్ పవర్ రావడం లేదు'],
        'hi': ['लैपटॉप ऑन नहीं हो रहा', 'पूरी तरह डेड', 'लैपटॉप चालू नहीं हो रहा', 'कोई लाइट नहीं आ रही']
    },
    'RO Water Not Flowing / Tank Empty': {
        'en': ['ro tank empty', 'ro water not flowing', 'purifier drop by drop', 'clean water stopped', 'ro motor runs no water'],
        'te': ['నీళ్లు అస్సలు రావడం లేదు', 'ట్యాంక్ ఖాళీగా ఉంది', 'నీరు చుక్క చుక్కగా', 'వాటర్ ఫిల్టర్ నీరు రావడం లేదు', 'ఆర్వో మోటార్', 'ఆర్వో నీరు రావడం లేదు'],
        'hi': ['टंकी खाली है', 'नल से पानी नहीं आ रहा', 'पानी बूंद-बूंद टपक रहा', 'पानी आना बंद', 'आरओ की मोटर', 'टैंक खाली है', 'आरओ पानी नहीं आ रहा']
    },
    'Geyser Not Heating Water': {
        'en': ['geyser not heating', 'cold water only geyser', 'geyser light on water cold', 'heating coil dead'],
        'te': ['గీజర్ నీటిని వేడి చేయడం లేదు', 'చల్లని నీళ్లే వస్తున్నాయి', 'నీరు వేడెక్కట్లేదు', 'హీటింగ్ కావడం లేదు'],
        'hi': ['गीजर पानी गर्म नहीं कर रहा', 'ठंडा पानी आ रहा है', 'पानी बिल्कुल गर्म नहीं', 'गीजर ठंडा पानी दे रहा']
    }
}


class MultilingualNLPEngine:
    """Provides keyword matching, cross-lingual symptom expansion, and language parsing."""

    @classmethod
    def match_multilingual_symptoms(cls, text: str) -> List[Tuple[str, float, str]]:
        """
        Scans input for multilingual symptom patterns.
        Returns sorted list of (problem_name, match_confidence, matched_phrase).
        """
        if not text:
            return []

        cleaned = MultilingualPreprocessor.clean_text(text)
        lang = MultilingualPreprocessor.detect_language(text)
        matches = []

        for problem, lang_dict in MULTILINGUAL_SYMPTOM_MAP.items():
            # Check target language phrases first, then others
            phrases_to_check = lang_dict.get(lang, []) + lang_dict.get('en', [])
            for phrase in phrases_to_check:
                phrase_clean = MultilingualPreprocessor.clean_text(phrase)
                if phrase_clean in cleaned:
                    score = min(0.95, 0.70 + (len(phrase_clean.split()) * 0.08))
                    matches.append((problem, score, phrase))
                else:
                    # Check individual token overlap
                    phrase_tokens = set(phrase_clean.split())
                    text_tokens = set(cleaned.split())
                    overlap = phrase_tokens.intersection(text_tokens)
                    if len(overlap) >= 2 and len(overlap) == len(phrase_tokens):
                        score = min(0.85, 0.60 + len(overlap) * 0.07)
                        matches.append((problem, score, " ".join(overlap)))

        # Sort by confidence descending
        matches.sort(key=lambda x: x[1], reverse=True)
        return matches

    @classmethod
    def enrich_query_tokens(cls, text: str) -> str:
        """
        Enriches a localized or short input text with canonical terms
        to assist downstream vectorization.
        """
        matches = cls.match_multilingual_symptoms(text)
        if matches:
            top_problem = matches[0][0]
            return f"{text} {top_problem.lower()}"
        return text
