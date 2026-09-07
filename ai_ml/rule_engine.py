"""
FIXCONNECT - Rule-Based Diagnostic Fallback Engine
Provides comprehensive heuristic matching when local ML confidence is below threshold,
or for short/irregular queries.
Covers all 10 device categories and 50+ problem types in English, Telugu, and Hindi.
Zero external API calls.
"""

import re
from typing import Dict, Any, Optional, Tuple
from ai_ml.preprocessor import MultilingualPreprocessor
from ai_ml.multilingual_nlp import MultilingualNLPEngine
from ai_ml.data.categories import (
    DEVICE_CATEGORIES,
    PROBLEM_TAXONOMY,
    REQUIRED_SKILLS_MAPPING,
    PROBLEM_SEVERITY
)
from ai_ml.data.causes_and_solutions import POSSIBLE_CAUSES_MAP, SUGGESTED_SOLUTIONS_MAP


class RuleBasedDiagnosticEngine:
    """Heuristic rule-based fallback engine with confidence scoring."""

    # Device keyword indicators
    DEVICE_KEYWORDS = {
        'Washing Machine': [
            'washing machine', 'washer', 'washing', 'front load', 'top load', 'spin tub', 'agitator',
            'whasing mashine', 'whasing', 'mashine',
            'వాషింగ్ మెషిన్', 'వాషింగ్ మెషీన్', 'మెషిన్', 'ఉతికే యంత్రం',
            'वॉशिंग मशीन', 'वाशिंग मशीन', 'धोने की मशीन'
        ],
        'Refrigerator': [
            'refrigerator', 'fridge', 'freezer', 'frige', 'compressor', 'cooling cabin',
            'రిఫ్రిజిరేటర్', 'ఫ్రిజ్', 'ఫ్రిడ్జ్', 'ఫ్రీజర్',
            'रेफ्रिजरेटर', 'फ्रिज', 'फ्रीजर', 'फ़्रिज'
        ],
        'Air Conditioner': [
            'air conditioner', 'ac', 'split ac', 'window ac', 'inverter ac', 'hvac', 'outdoor unit',
            'ఎయిర్ కండీషనర్', 'ఏసీ', 'ఏసి', 'కూలర్',
            'एयर कंडीशनर', 'एसी', 'एयरकंडीशनर'
        ],
        'Television': [
            'television', 'tv', 'led tv', 'smart tv', 'oled', 'lcd', 'screen', 'display panel',
            'టెలివిజన్', 'టీవీ', 'టివి', 'స్క్రీన్',
            'टेलीविज़न', 'टीवी', 'एलईडी टीवी', 'स्मार्ट टीवी'
        ],
        'Microwave Oven': [
            'microwave', 'oven', 'microwave oven', 'convection', 'magnetron', 'turntable',
            'మైక్రోవేవ్', 'ఓవెన్', 'మైక్రోవేవ్ ఓవెన్',
            'माइक्रोवेव', 'ओवन', 'माइक्रोवेव ओवन'
        ],
        'Laptop': [
            'laptop', 'notebook', 'macbook', 'thinkpad', 'ultrabook',
            'ల్యాప్‌టాప్', 'ల్యాప్‌టాప్‌',
            'लैपटॉप', 'नोटबुक'
        ],
        'Desktop Computer': [
            'desktop', 'computer', 'pc', 'cpu cabinet', 'smps', 'monitor',
            'డెస్క్‌టాప్', 'కంప్యూటర్', 'సిపియు',
            'डेस्कटॉप', 'कंप्यूटर', 'सीपीयू'
        ],
        'Mobile Phone': [
            'mobile phone', 'cellphone', 'mobile', 'phone', 'smartphone', 'iphone', 'android', 'cell phone',
            'మొబైల్ ఫోన్', 'మొబైల్', 'ఫోన్', 'స్మార్ట్‌ఫోన్',
            'मोबाइल फोन', 'मोबाइल', 'फ़ोन', 'फोन', 'स्मार्टफोन'
        ],
        'Printer & Scanner': [
            'printer & scanner', 'printer and scanner', 'printer', 'scanner', 'cartridge', 'toner', 'printout', 'paper jam',
            'ప్రింటర్', 'స్కానర్', 'ప్రింటర్‌',
            'प्रिंटर', 'स्कैनर', 'प्रिंट'
        ],
        'Water Purifier & Geyser': [
            'water purifier', 'purifier', 'ro', 'geyser', 'water heater', 'kent ro', 'aquaguard',
            'వాటర్ ప్యూరిఫైయర్', 'గీజర్', 'ఆర్వో', 'ప్యూరిఫైయర్', 'వాటర్ హీటర్',
            'वाटर प्यूरीफायर', 'गीजर', 'आरो', 'आरओ', 'प्यूरीफायर', 'वाटर हीटर'
        ]
    }

    # Problem symptom rules
    PROBLEM_RULES = [
        # Washing Machine
        {
            'device': 'Washing Machine',
            'problem': 'Water Inlet Problem',
            'patterns': [
                r'wat+er.*(not )?(coming|entering|filling|inlet)',
                r'tap open (but )?no water',
                r'నీళ్లు? (రావడం లేదు|నిండటం లేదు)',
                r'पानी (नहीं आ रहा|नहीं भर रहा|नहीं ले रही)',
                r'pani (nahi|nai) (aa raha|le raha|bhar raha|aata)',
                r'neellu (ravadam ledu|teesukovatledu)',
                r'not taking water|no water intake'
            ],
            'confidence': 0.88
        },
        {
            'device': 'Washing Machine',
            'problem': 'Drainage Blockage',
            'patterns': [
                r'not drain(ing)?',
                r'water (not going out|stays inside|remains in drum)',
                r'drain error|drain pipe blocked',
                r'నీరు బయటకు పోవడం లేదు|డ్రైనేజ్',
                r'पानी (बाहर नहीं निकल|ड्रेन नहीं|निकासी)'
            ],
            'confidence': 0.88
        },
        {
            'device': 'Washing Machine',
            'problem': 'Spin & Vibration Noise',
            'patterns': [
                r'loud banging|vibrat(ing|ion)|heavy thumping|shaking too much',
                r'spin (noise|sound|cycle loud)',
                r'స్పిన్.*శబ్దం|విపరీతంగా ఊగు|వైబ్రేషన్',
                r'स्पिन.*आवाज|बहुत तेज हिल|खड़खड़ाहट'
            ],
            'confidence': 0.88
        },

        # Refrigerator
        {
            'device': 'Refrigerator',
            'problem': 'No Cooling / Warm Cabin',
            'patterns': [
                r'(no|not|zero) cool(ing)?|warm cabin|cooling problem|fridge warm|milk sour',
                r'కూలింగ్ (అవ్వడం లేదు|సమస్య|లేదు)|చల్లగా చేయడం లేదు|చల్లదనం లేదు',
                r'(ठंडा नहीं|कूलिंग नहीं|दूध खराब|अंदर कूलिंग)'
            ],
            'confidence': 0.90
        },
        {
            'device': 'Refrigerator',
            'problem': 'Compressor Continuous Running',
            'patterns': [
                r'compressor (running|runs) (continuously|non stop|24 hours)',
                r'motor never shuts off',
                r'కంప్రెసర్.*ఆగకుండా',
                r'कंप्रेसर.*लगातार'
            ],
            'confidence': 0.86
        },
        {
            'device': 'Refrigerator',
            'problem': 'Excessive Frost & Ice Buildup',
            'patterns': [
                r'excessive ice|frost buildup|ice sheets|freezer choked with ice',
                r'మంచు గడ్డకట్టి|ఐస్ ఎక్కువై',
                r'बहुत ज्यादा बर्फ|बर्फ जम गई'
            ],
            'confidence': 0.88
        },

        # Air Conditioner
        {
            'device': 'Air Conditioner',
            'problem': 'AC Not Cooling / Warm Air',
            'patterns': [
                r'ac (is )?(not )?cool(ing)?|blowing warm air|no chill ac|room warm ac',
                r'ఏసీ.*చల్లని గాలి రావడం లేదు|ఏసీ.*వేడి గాలి|ఏసీ కూలింగ్',
                r'एसी.*ठंडा नहीं|एसी.*गर्म हवा|एसी.*कूलिंग नहीं'
            ],
            'confidence': 0.90
        },
        {
            'device': 'Air Conditioner',
            'problem': 'Water Dripping / Indoor Leaking',
            'patterns': [
                r'water (dripping|leaking) inside|indoor unit leak|water down wall',
                r'ఏసీ నుండి నీరు కారు|గది లోపల.*నీరు',
                r'एसी से पानी टपक|कमरे के अंदर.*पानी'
            ],
            'confidence': 0.88
        },
        {
            'device': 'Air Conditioner',
            'problem': 'High Power Tripping / MCB Trip',
            'patterns': [
                r'ac (trips|tripping) mcb|breaker trip|short circuit ac',
                r'ఏసీ.*ఎంసీబీ ట్రిప్|పవర్ కట్ ఏసీ',
                r'एसी.*एमसीबी ट्रिप|बिजली चली जाती है'
            ],
            'confidence': 0.92
        },

        # Television
        {
            'device': 'Television',
            'problem': 'Black Screen With Audio Working',
            'patterns': [
                r'black screen (with )?audio|sound working no picture|dark screen audio',
                r'voice audible no display|backlight dead',
                r'సౌండ్ వస్తోంది బొమ్మ రావట్లేదు|స్క్రీన్ బ్లాక్|పిక్చర్ కనిపించడం లేదు',
                r'आवाज आ रही है स्क्रीन काली|पिक्चर नहीं आ रही साउंड|डिस्प्ले गायब आवाज'
            ],
            'confidence': 0.92
        },
        {
            'device': 'Television',
            'problem': 'No Power / Standby Red Light Only',
            'patterns': [
                r'red light only|stuck in standby|tv won\'t turn on|tv completely dead',
                r'టీవీ ఆన్ కావడం లేదు|ఎరుపు లైట్ మాత్రమే|టీవీ డెడ్',
                r'टीवी ऑन नहीं हो रहा|सिर्फ लाल बत्ती|टीवी में कोई पावर'
            ],
            'confidence': 0.88
        },

        # Microwave Oven
        {
            'device': 'Microwave Oven',
            'problem': 'Microwave Runs But Not Heating',
            'patterns': [
                r'microwave (runs )?not heating|plate spins food cold|zero heat microwave',
                r'ఆహారం వేడెక్కట్లేదు|వేడి పుట్టడం లేదు|మైక్రోవేవ్ హీట్',
                r'खाना गर्म नहीं हो रहा|हीटिंग बिल्कुल नहीं|माइक्रोवेव गर्म नहीं'
            ],
            'confidence': 0.90
        },
        {
            'device': 'Microwave Oven',
            'problem': 'Sparking / Arcing Inside Cavity',
            'patterns': [
                r'sparks? inside|arcing|flames microwave|sparking mica',
                r'మంటలు మరియు స్పార్క్స్|మెరుపులు.*ఓవెన్|స్పార్కింగ్',
                r'चिंगारियां|आग निकल रही|स्पार्किंग'
            ],
            'confidence': 0.94
        },

        # Laptop & Computer
        {
            'device': 'Laptop',
            'problem': 'Laptop Not Powering On / Dead',
            'patterns': [
                r'laptop dead|laptop not powering on|won\'t boot laptop|power button does nothing',
                r'ల్యాప్‌టాప్ ఆన్ కావడం లేదు|పూర్తిగా డెడ్|ల్యాప్‌టాప్ పవర్',
                r'लैपटॉप बिल्कुल ऑन नहीं|पूरी तरह डेड|लैपटॉप चालू नहीं'
            ],
            'confidence': 0.90
        },
        {
            'device': 'Laptop',
            'problem': 'Overheating & Sudden Shutdown',
            'patterns': [
                r'laptop.*(burning |extremely |very )?hot|overheating|laptop.*shut(s)? (down|off)|shut(s)? (down|off).*laptop|fan loud hot laptop',
                r'ల్యాప్‌టాప్.*వేడెక్కి|షట్ డౌన్.*హీట్',
                r'लैपटॉप.*गर्म होकर|हीटिंग.*बंद'
            ],
            'confidence': 0.88
        },

        # Water Purifier & Geyser
        {
            'device': 'Water Purifier & Geyser',
            'problem': 'RO Water Not Flowing / Tank Empty',
            'patterns': [
                r'ro (tank empty|water not flowing|drop by drop|no clean water)',
                r'వాటర్ ప్యూరిఫైయర్.*నీళ్లు రావడం లేదు|ట్యాంక్ ఖాళీగా',
                r'आरो.*पानी नहीं आ रहा|टंकी खाली है'
            ],
            'confidence': 0.90
        },
        {
            'device': 'Water Purifier & Geyser',
            'problem': 'Geyser Not Heating Water',
            'patterns': [
                r'geyser not heating|water heater cold water|heating coil dead geyser',
                r'గీజర్ నీటిని వేడి చేయడం లేదు|గీజర్.*చల్లని నీళ్లే|హీటింగ్ కావడం లేదు',
                r'गीजर पानी गर्म नहीं|गीजर ठंडा पानी|गीजर हीटिंग नहीं'
            ],
            'confidence': 0.90
        },
        {
            'device': 'Water Purifier & Geyser',
            'problem': 'Electric Shock / Earthing Leakage on Tap',
            'patterns': [
                r'electric shock (tap|running water)|current tap geyser|earthing leakage',
                r'నల్లా పట్టుకుంటే కరెంట్ షాక్|విద్యుత్ షాక్ గీజర్',
                r'नल में करंट|बिजली का झटका|अर्थिंग लीकेज'
            ],
            'confidence': 0.95
        }
    ]

    @classmethod
    def detect_device(cls, text: str) -> Optional[str]:
        """Identifies device category from keyword rules, prioritizing longest matches."""
        text_lower = text.lower()
        best_device = None
        best_len = 0
        for device, keywords in cls.DEVICE_KEYWORDS.items():
            for kw in keywords:
                matched = False
                if len(kw) <= 3 and kw.isascii() and kw.isalpha():
                    if re.search(r'\b' + re.escape(kw) + r'\b', text_lower):
                        matched = True
                elif kw in text_lower:
                    matched = True

                if matched and len(kw) > best_len:
                    best_len = len(kw)
                    best_device = device
        return best_device

    @classmethod
    def evaluate(cls, text: str) -> Optional[Dict[str, Any]]:
        """
        Executes heuristic rule matching on input text.
        Returns dictionary with diagnosis details or None if no rules fire.
        """
        if not text or len(text.strip()) < 3:
            return None

        # 1. Check direct multilingual keyword engine first
        device = cls.detect_device(text)
        multilingual_matches = MultilingualNLPEngine.match_multilingual_symptoms(text)
        if multilingual_matches:
            if device and device in PROBLEM_TAXONOMY:
                dev_probs = set(PROBLEM_TAXONOMY[device])
                filtered = [m for m in multilingual_matches if m[0] in dev_probs]
                if filtered:
                    multilingual_matches = filtered
            top_problem, confidence, matched_phrase = multilingual_matches[0]
            # Find device from problem if not directly in text
            if not device:
                for dev, probs in PROBLEM_TAXONOMY.items():
                    if top_problem in probs:
                        device = dev
                        break
            device = device or 'Washing Machine'

            severity = PROBLEM_SEVERITY.get(top_problem, 'MEDIUM')
            skills = REQUIRED_SKILLS_MAPPING.get(top_problem, ['General Appliance Repair'])
            causes = POSSIBLE_CAUSES_MAP.get(top_problem, ['General component failure'])
            solutions = SUGGESTED_SOLUTIONS_MAP.get(top_problem, ['Inspect with a technician'])

            return {
                'device': device,
                'problem': top_problem,
                'confidence': confidence,
                'severity': severity,
                'skills': skills,
                'causes': causes,
                'solutions': solutions,
                'matched_rule': matched_phrase,
                'is_fallback': True
            }

        # 2. Check regex patterns
        text_clean = MultilingualPreprocessor.clean_text(text)
        for rule in cls.PROBLEM_RULES:
            for pattern in rule['patterns']:
                if re.search(pattern, text_clean, re.IGNORECASE):
                    problem = rule['problem']
                    device = rule['device']
                    confidence = rule['confidence']
                    severity = PROBLEM_SEVERITY.get(problem, 'MEDIUM')
                    skills = REQUIRED_SKILLS_MAPPING.get(problem, ['General Appliance Repair'])
                    causes = POSSIBLE_CAUSES_MAP.get(problem, ['General component failure'])
                    solutions = SUGGESTED_SOLUTIONS_MAP.get(problem, ['Inspect with a technician'])

                    return {
                        'device': device,
                        'problem': problem,
                        'confidence': confidence,
                        'severity': severity,
                        'skills': skills,
                        'causes': causes,
                        'solutions': solutions,
                        'matched_rule': pattern,
                        'is_fallback': True
                    }

        # 3. Default device fallback if device was detected but problem was vague
        detected_dev = cls.detect_device(text)
        if detected_dev:
            default_prob = PROBLEM_TAXONOMY[detected_dev][0]
            return {
                'device': detected_dev,
                'problem': default_prob,
                'confidence': 0.45,  # Low confidence
                'severity': 'MEDIUM',
                'skills': REQUIRED_SKILLS_MAPPING.get(default_prob, ['Appliance Diagnostics']),
                'causes': POSSIBLE_CAUSES_MAP.get(default_prob, ['General operational issue']),
                'solutions': SUGGESTED_SOLUTIONS_MAP.get(default_prob, ['Book doorstep technician inspection']),
                'matched_rule': 'device_keyword_default',
                'is_fallback': True
            }

        return None
