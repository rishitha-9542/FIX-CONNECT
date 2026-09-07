"""
FIXCONNECT - Multilingual Benchmark Dataset
Comprehensive test vectors and diagnostic ground-truth scenarios for:
- English
- Telugu (తెలుగు)
- Hindi (हिन्दी)

Covering all 10 device categories in FixConnect.
Used for continuous integration, regression testing, and offline NLP accuracy validation.
Strictly zero external APIs.
"""

from typing import List, Dict, Any

MULTILINGUAL_BENCHMARKS: List[Dict[str, Any]] = [
    # 1. WASHING MACHINE
    {
        "id": "BM-WM-001",
        "device": "Washing Machine",
        "language": "en",
        "input_text": "Water leaking from bottom of washing machine during high spin cycle",
        "expected_problem": "Water Leaking From Bottom",
        "expected_severity": "HIGH",
        "expected_skills": ["Washing Machine Repair", "Plumbing & Seal Replacement"]
    },
    {
        "id": "BM-WM-002",
        "device": "Washing Machine",
        "language": "te",
        "input_text": "వాషింగ్ మెషిన్ అడుగు భాగం నుండి నీరు కారుతోంది స్పిన్ సమయంలో",
        "expected_problem": "Water Leaking From Bottom",
        "expected_severity": "HIGH",
        "expected_skills": ["Washing Machine Repair", "Plumbing & Seal Replacement"]
    },
    {
        "id": "BM-WM-003",
        "device": "Washing Machine",
        "language": "hi",
        "input_text": "वॉशिंग मशीन के नीचे से पानी टपक रहा है जब स्पिन चल रहा होता है",
        "expected_problem": "Water Leaking From Bottom",
        "expected_severity": "HIGH",
        "expected_skills": ["Washing Machine Repair", "Plumbing & Seal Replacement"]
    },
    {
        "id": "BM-WM-004",
        "device": "Washing Machine",
        "language": "en",
        "input_text": "Washing machine won't drain dirty water showing drainage error",
        "expected_problem": "Drainage Blockage",
        "expected_severity": "MEDIUM",
        "expected_skills": ["Washing Machine Repair", "Drain Pump Service"]
    },
    {
        "id": "BM-WM-005",
        "device": "Washing Machine",
        "language": "te",
        "input_text": "వాషింగ్ మెషిన్ లో మురుగు నీరు బయటకు పోవడం లేదు డ్రెయిన్ పైపు బ్లాక్ అయింది",
        "expected_problem": "Drainage Blockage",
        "expected_severity": "MEDIUM",
        "expected_skills": ["Washing Machine Repair", "Drain Pump Service"]
    },
    {
        "id": "BM-WM-006",
        "device": "Washing Machine",
        "language": "hi",
        "input_text": "वॉशिंग मशीन से गंदा पानी बाहर नहीं निकल रहा ड्रेन जाम है",
        "expected_problem": "Drainage Blockage",
        "expected_severity": "MEDIUM",
        "expected_skills": ["Washing Machine Repair", "Drain Pump Service"]
    },

    # 2. REFRIGERATOR
    {
        "id": "BM-REF-001",
        "device": "Refrigerator",
        "language": "en",
        "input_text": "Double door refrigerator is not cooling warm cabin food spoiling",
        "expected_problem": "No Cooling / Warm Cabin",
        "expected_severity": "HIGH",
        "expected_skills": ["Refrigerator Repair", "Gas Charging (R134a/R600a)"]
    },
    {
        "id": "BM-REF-002",
        "device": "Refrigerator",
        "language": "te",
        "input_text": "ఫ్రిజ్ అస్సలు కూలింగ్ చేయడం లేదు క్యాబిన్ వేడిగా ఉంది పాలు పాడైపోతున్నాయి",
        "expected_problem": "No Cooling / Warm Cabin",
        "expected_severity": "HIGH",
        "expected_skills": ["Refrigerator Repair", "Gas Charging (R134a/R600a)"]
    },
    {
        "id": "BM-REF-003",
        "device": "Refrigerator",
        "language": "hi",
        "input_text": "फ्रिज बिल्कुल भी ठंडा नहीं कर रहा है केबिन गर्म है और खाना खराब हो रहा है",
        "expected_problem": "No Cooling / Warm Cabin",
        "expected_severity": "HIGH",
        "expected_skills": ["Refrigerator Repair", "Gas Charging (R134a/R600a)"]
    },

    # 3. AIR CONDITIONER
    {
        "id": "BM-AC-001",
        "device": "Air Conditioner",
        "language": "en",
        "input_text": "Split AC running but blowing warm air not cooling the room",
        "expected_problem": "AC Not Cooling / Warm Air",
        "expected_severity": "HIGH",
        "expected_skills": ["AC Repair", "Refrigerant Gas Charging (R32/R410A)"]
    },
    {
        "id": "BM-AC-002",
        "device": "Air Conditioner",
        "language": "te",
        "input_text": "ఏసీ ఆన్ లో ఉంది కానీ చల్లదనం రావడం లేదు కేవలం వేడి గాలి వస్తోంది",
        "expected_problem": "AC Not Cooling / Warm Air",
        "expected_severity": "HIGH",
        "expected_skills": ["AC Repair", "Refrigerant Gas Charging (R32/R410A)"]
    },
    {
        "id": "BM-AC-003",
        "device": "Air Conditioner",
        "language": "hi",
        "input_text": "एसी चालू है लेकिन ठंडा नहीं कर रहा केवल गर्म हवा फेंक रहा है",
        "expected_problem": "AC Not Cooling / Warm Air",
        "expected_severity": "HIGH",
        "expected_skills": ["AC Repair", "Refrigerant Gas Charging (R32/R410A)"]
    },

    # 4. TELEVISION
    {
        "id": "BM-TV-001",
        "device": "Television",
        "language": "en",
        "input_text": "LED TV has sound and audio working clearly but screen is completely black",
        "expected_problem": "Black Screen With Audio Working",
        "expected_severity": "HIGH",
        "expected_skills": ["TV Repair", "Backlight Strip Replacement"]
    },
    {
        "id": "BM-TV-002",
        "device": "Television",
        "language": "te",
        "input_text": "టీవీలో శబ్దం స్పష్టంగా వస్తోంది కానీ స్క్రీన్ పై బొమ్మ రావడం లేదు చీకటిగా ఉంది",
        "expected_problem": "Black Screen With Audio Working",
        "expected_severity": "HIGH",
        "expected_skills": ["TV Repair", "Backlight Strip Replacement"]
    },
    {
        "id": "BM-TV-003",
        "device": "Television",
        "language": "hi",
        "input_text": "टीवी में आवाज बिल्कुल साफ आ रही है लेकिन स्क्रीन पूरी तरह से काली है",
        "expected_problem": "Black Screen With Audio Working",
        "expected_severity": "HIGH",
        "expected_skills": ["TV Repair", "Backlight Strip Replacement"]
    },

    # 5. MICROWAVE OVEN
    {
        "id": "BM-MW-001",
        "device": "Microwave Oven",
        "language": "en",
        "input_text": "Microwave turns on and runs but food is not heating remaining cold",
        "expected_problem": "Microwave Runs But Not Heating",
        "expected_severity": "HIGH",
        "expected_skills": ["Microwave Repair", "Magnetron Testing & Replacement"]
    },
    {
        "id": "BM-MW-002",
        "device": "Microwave Oven",
        "language": "te",
        "input_text": "మైక్రోవేవ్ ఓవెన్ లో ప్లేట్ తిరుగుతోంది కానీ ఆహారం వేడెక్కడం లేదు చల్లగానే ఉంది",
        "expected_problem": "Microwave Runs But Not Heating",
        "expected_severity": "HIGH",
        "expected_skills": ["Microwave Repair", "Magnetron Testing & Replacement"]
    },
    {
        "id": "BM-MW-003",
        "device": "Microwave Oven",
        "language": "hi",
        "input_text": "माइक्रोवेव में प्लेट घूम रही है पर खाना बिल्कुल गर्म नहीं हो रहा",
        "expected_problem": "Microwave Runs But Not Heating",
        "expected_severity": "HIGH",
        "expected_skills": ["Microwave Repair", "Magnetron Testing & Replacement"]
    },

    # 6. LAPTOP
    {
        "id": "BM-LAP-001",
        "device": "Laptop",
        "language": "en",
        "input_text": "Laptop running very hot fan loud overheating and sudden shutdown",
        "expected_problem": "Overheating & Sudden Shutdown",
        "expected_severity": "MEDIUM",
        "expected_skills": ["Laptop Repair", "Thermal Paste & Heatsink"]
    },
    {
        "id": "BM-LAP-002",
        "device": "Laptop",
        "language": "te",
        "input_text": "ల్యాప్‌టాప్ విపరీతంగా వేడెక్కిపోతోంది ఫ్యాన్ సౌండ్ ఎక్కువై ఆగిపోతోంది",
        "expected_problem": "Overheating & Sudden Shutdown",
        "expected_severity": "MEDIUM",
        "expected_skills": ["Laptop Repair", "Thermal Paste & Heatsink"]
    },
    {
        "id": "BM-LAP-003",
        "device": "Laptop",
        "language": "hi",
        "input_text": "लैपटॉप बहुत ज्यादा गर्म हो रहा है पंखा तेज घूमकर अचानक बंद हो जाता है",
        "expected_problem": "Overheating & Sudden Shutdown",
        "expected_severity": "MEDIUM",
        "expected_skills": ["Laptop Repair", "Thermal Paste & Heatsink"]
    },

    # 7. DESKTOP COMPUTER
    {
        "id": "BM-PC-001",
        "device": "Desktop Computer",
        "language": "en",
        "input_text": "Desktop CPU turns on with beep codes but no display on monitor",
        "expected_problem": "Desktop No Display / Beep Codes",
        "expected_severity": "HIGH",
        "expected_skills": ["Desktop Computer Repair", "RAM / Motherboard Testing"]
    },

    # 8. MOBILE PHONE
    {
        "id": "BM-MOB-001",
        "device": "Mobile Phone",
        "language": "en",
        "input_text": "Mobile phone touch screen is cracked and unresponsive to touches",
        "expected_problem": "Display Cracked / Touch Unresponsive",
        "expected_severity": "HIGH",
        "expected_skills": ["Mobile Repair", "Display Assembly Replacement"]
    },

    # 9. PRINTER & SCANNER
    {
        "id": "BM-PRT-001",
        "device": "Printer & Scanner",
        "language": "en",
        "input_text": "Printer paper jam in feed roller mechanism red error light on",
        "expected_problem": "Paper Jam in Roller Feed",
        "expected_severity": "HIGH",
        "expected_skills": ["Printer Repair", "Roller & Paper Feed Mechanism"]
    },

    # 10. WATER PURIFIER & GEYSER
    {
        "id": "BM-WPG-001",
        "device": "Water Purifier & Geyser",
        "language": "en",
        "input_text": "RO water purifier pump running but water not flowing tank is empty",
        "expected_problem": "RO Water Not Flowing / Tank Empty",
        "expected_severity": "HIGH",
        "expected_skills": ["RO Purifier Repair", "Booster Pump Diagnostics"]
    },
    {
        "id": "BM-WPG-002",
        "device": "Water Purifier & Geyser",
        "language": "te",
        "input_text": "ఆర్వో మోటార్ తిరుగుతోంది కానీ ట్యాప్ నుండి నీరు రావడం లేదు ట్యాంక్ ఖాళీగా ఉంది",
        "expected_problem": "RO Water Not Flowing / Tank Empty",
        "expected_severity": "HIGH",
        "expected_skills": ["RO Purifier Repair", "Booster Pump Diagnostics"]
    },
    {
        "id": "BM-WPG-003",
        "device": "Water Purifier & Geyser",
        "language": "hi",
        "input_text": "आरओ की मोटर चल रही है लेकिन नल से पानी नहीं आ रहा टैंक खाली है",
        "expected_problem": "RO Water Not Flowing / Tank Empty",
        "expected_severity": "HIGH",
        "expected_skills": ["RO Purifier Repair", "Booster Pump Diagnostics"]
    },
    {
        "id": "BM-WPG-004",
        "device": "Water Purifier & Geyser",
        "language": "en",
        "input_text": "Geyser power light on but not heating water at all in bathroom",
        "expected_problem": "Geyser Not Heating Water",
        "expected_severity": "HIGH",
        "expected_skills": ["Geyser Repair", "Heating Element Replacement"]
    },
    {
        "id": "BM-WPG-005",
        "device": "Water Purifier & Geyser",
        "language": "te",
        "input_text": "గీజర్ లో లైట్ వెలుగుతోంది కానీ వేడి నీళ్లు రావడం లేదు చన్నీళ్లు మాత్రమే వస్తున్నాయి",
        "expected_problem": "Geyser Not Heating Water",
        "expected_severity": "HIGH",
        "expected_skills": ["Geyser Repair", "Heating Element Replacement"]
    },
    {
        "id": "BM-WPG-006",
        "device": "Water Purifier & Geyser",
        "language": "hi",
        "input_text": "गीजर चालू है पर गर्म पानी नहीं आ रहा केवल ठंडा पानी आ रहा है",
        "expected_problem": "Geyser Not Heating Water",
        "expected_severity": "HIGH",
        "expected_skills": ["Geyser Repair", "Heating Element Replacement"]
    }
]


def get_all_benchmarks() -> List[Dict[str, Any]]:
    return MULTILINGUAL_BENCHMARKS


def get_benchmarks_by_device(device: str) -> List[Dict[str, Any]]:
    return [b for b in MULTILINGUAL_BENCHMARKS if b["device"].lower() == device.lower()]


def get_benchmarks_by_language(lang: str) -> List[Dict[str, Any]]:
    return [b for b in MULTILINGUAL_BENCHMARKS if b["language"] == lang]
