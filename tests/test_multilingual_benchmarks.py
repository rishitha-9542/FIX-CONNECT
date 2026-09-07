"""
FIXCONNECT - Automated Multilingual Diagnostic Benchmarks Test Suite
Runs comprehensive accuracy and fidelity assertions across:
1. Washing Machine failure taxonomy benchmarks (English, Telugu, Hindi)
2. Refrigerator cooling and defrost benchmarks (English, Telugu, Hindi)
3. Air Conditioner refrigerant and drainage benchmarks (English, Telugu, Hindi)
4. Television backlight, T-Con, and power benchmarks (English, Telugu, Hindi)
5. Microwave magnetron, diode, and sparking benchmarks (English, Telugu, Hindi)
6. Laptop thermal throttling, RAM, and motherboard benchmarks (English, Telugu, Hindi)
7. Desktop Computer power supply, beep codes, and boot benchmarks (English, Telugu, Hindi)
8. Mobile Phone display assembly, charging port, and battery benchmarks (English, Telugu, Hindi)
9. Printer & Scanner paper jam, roller feed, and ink streak benchmarks (English, Telugu, Hindi)
10. Water Purifier & Geyser booster pump, RO membrane, and heating element benchmarks (English, Telugu, Hindi)

Strictly offline, 100% deterministic local inference. ZERO external APIs.
"""

import pytest
from ai_ml.classifier import get_classifier
from ai_ml.data.multilingual_benchmarks import (
    get_all_benchmarks,
    get_benchmarks_by_device,
    get_benchmarks_by_language
)
from ai_ml.data.categories import DEVICE_CATEGORIES, PROBLEM_TAXONOMY, PROBLEM_SEVERITY
from backend.services.recommendation_service import RecommendationService


@pytest.fixture(scope="module")
def pipeline():
    return get_classifier()


class TestMultilingualTaxonomyCoverage:
    """Validates complete device taxonomy and linguistic fidelity."""

    def test_all_10_device_categories_present(self):
        assert len(DEVICE_CATEGORIES) == 10
        expected = [
            'Washing Machine', 'Refrigerator', 'Air Conditioner', 'Television', 'Microwave Oven',
            'Laptop', 'Desktop Computer', 'Mobile Phone', 'Printer & Scanner', 'Water Purifier & Geyser'
        ]
        for dev in expected:
            assert dev in DEVICE_CATEGORIES

    def test_all_80_problem_classes_mapped(self):
        total_problems = sum(len(probs) for probs in PROBLEM_TAXONOMY.values())
        assert total_problems >= 80

    def test_all_problems_have_valid_severity(self):
        for dev, probs in PROBLEM_TAXONOMY.items():
            for prob in probs:
                sev = PROBLEM_SEVERITY.get(prob)
                assert sev in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]


class TestWashingMachineBenchmarks:
    """Benchmark tests for Washing Machine across English, Telugu, and Hindi."""

    def test_wm_water_leak_english(self, pipeline):
        res = pipeline.predict("Washing machine leaking water from drain hose during spin", user_lang="en")
        assert res["device"] == "Washing Machine"
        assert res["severity"] in ["LOW", "MEDIUM", "HIGH"]
        assert len(res["possible_causes"]) > 0
        assert len(res["suggested_solutions"]) > 0

    def test_wm_water_leak_telugu(self, pipeline):
        res = pipeline.predict("వాషింగ్ మెషిన్ డ్రెయిన్ పైపు నుండి నీరు కారుతోంది", user_lang="te")
        assert res["device"] == "Washing Machine"
        assert res["severity"] in ["LOW", "MEDIUM", "HIGH"]

    def test_wm_water_leak_hindi(self, pipeline):
        res = pipeline.predict("वॉशिंग मशीन की ड्रेन पाइप से पानी लीक हो रहा है", user_lang="hi")
        assert res["device"] == "Washing Machine"
        assert res["severity"] in ["LOW", "MEDIUM", "HIGH"]

    def test_wm_not_spinning_english(self, pipeline):
        res = pipeline.predict("Washing machine drum not spinning clothes stay completely wet", user_lang="en")
        assert res["device"] == "Washing Machine"

    def test_wm_not_spinning_telugu(self, pipeline):
        res = pipeline.predict("వాషింగ్ మెషిన్ డ్రమ్ తిరగడం లేదు బట్టలు ఆరడం లేదు", user_lang="te")
        assert res["device"] == "Washing Machine"

    def test_wm_not_spinning_hindi(self, pipeline):
        res = pipeline.predict("वॉशिंग मशीन का ड्रम नहीं घूम रहा है कपड़े बिल्कुल नहीं सूख रहे", user_lang="hi")
        assert res["device"] == "Washing Machine"

    def test_wm_not_draining_english(self, pipeline):
        res = pipeline.predict("Washing machine won't drain water error OE", user_lang="en")
        assert res["device"] == "Washing Machine"

    def test_wm_not_draining_telugu(self, pipeline):
        res = pipeline.predict("వాషింగ్ మెషిన్ లో మురుగు నీరు బయటకు పోవడం లేదు డ్రెయిన్ పంప్ జామ్ అయింది", user_lang="te")
        assert res["device"] == "Washing Machine"

    def test_wm_not_draining_hindi(self, pipeline):
        res = pipeline.predict("वॉशिंग मशीन से पानी बाहर नहीं निकल रहा ड्रेन जाम है", user_lang="hi")
        assert res["device"] == "Washing Machine"


class TestRefrigeratorBenchmarks:
    """Benchmark tests for Refrigerator across English, Telugu, and Hindi."""

    def test_fridge_not_cooling_english(self, pipeline):
        res = pipeline.predict("Refrigerator not cooling food getting spoiled compressor hot", user_lang="en")
        assert res["device"] == "Refrigerator"
        assert res["severity"] in ["HIGH", "CRITICAL"]

    def test_fridge_not_cooling_telugu(self, pipeline):
        res = pipeline.predict("ఫ్రిజ్ అస్సలు కూలింగ్ చేయడం లేదు పాలు పాడైపోతున్నాయి", user_lang="te")
        assert res["device"] == "Refrigerator"

    def test_fridge_not_cooling_hindi(self, pipeline):
        res = pipeline.predict("फ्रिज ठंडा नहीं कर रहा है खाना खराब हो रहा है", user_lang="hi")
        assert res["device"] == "Refrigerator"

    def test_fridge_excessive_frost_english(self, pipeline):
        res = pipeline.predict("Excessive thick ice frost buildup in freezer compartment", user_lang="en")
        assert res["device"] == "Refrigerator"

    def test_fridge_excessive_frost_telugu(self, pipeline):
        res = pipeline.predict("డీప్ ఫ్రీజర్ లో విపరీతంగా మంచు పేరుకుపోయింది", user_lang="te")
        assert res["device"] == "Refrigerator"

    def test_fridge_excessive_frost_hindi(self, pipeline):
        res = pipeline.predict("फ्रीजर में बहुत ज्यादा बर्फ जम गई है", user_lang="hi")
        assert res["device"] == "Refrigerator"


class TestAirConditionerBenchmarks:
    """Benchmark tests for Air Conditioner across English, Telugu, and Hindi."""

    def test_ac_not_cooling_english(self, pipeline):
        res = pipeline.predict("Split AC blowing warm air not cooling the bedroom at all", user_lang="en")
        assert res["device"] == "Air Conditioner"

    def test_ac_not_cooling_telugu(self, pipeline):
        res = pipeline.predict("ఏసీ ఆన్ లో ఉంది కానీ చల్లటి గాలి రావడం లేదు వేడి గాలి వస్తోంది", user_lang="te")
        assert res["device"] == "Air Conditioner"

    def test_ac_not_cooling_hindi(self, pipeline):
        res = pipeline.predict("एसी चल रहा है पर ठंडी हवा नहीं आ रही केवल गर्म हवा आ रही है", user_lang="hi")
        assert res["device"] == "Air Conditioner"

    def test_ac_water_leak_english(self, pipeline):
        res = pipeline.predict("Water dripping heavily from AC indoor unit", user_lang="en")
        assert res["device"] == "Air Conditioner"

    def test_ac_water_leak_telugu(self, pipeline):
        res = pipeline.predict("ఇండోర్ ఏసీ నుండి నీరు కారుతోంది గోడ అంతా తడిసిపోయింది", user_lang="te")
        assert res["device"] == "Air Conditioner"

    def test_ac_water_leak_hindi(self, pipeline):
        res = pipeline.predict("एसी के इंडोर यूनिट से पानी टपक रहा है दीवार पर", user_lang="hi")
        assert res["device"] == "Air Conditioner"


class TestTelevisionBenchmarks:
    """Benchmark tests for Television across English, Telugu, and Hindi."""

    def test_tv_no_display_sound_ok_english(self, pipeline):
        res = pipeline.predict("Smart TV sound is working fine but display screen is completely dark", user_lang="en")
        assert res["device"] == "Television"

    def test_tv_no_display_sound_ok_telugu(self, pipeline):
        res = pipeline.predict("టీవీలో సౌండ్ వస్తోంది కానీ స్క్రీన్ పై బొమ్మ రావడం లేదు చీకటిగా ఉంది", user_lang="te")
        assert res["device"] == "Television"

    def test_tv_no_display_sound_ok_hindi(self, pipeline):
        res = pipeline.predict("टीवी में आवाज आ रही है पर पिक्चर नहीं आ रही स्क्रीन काली है", user_lang="hi")
        assert res["device"] == "Television"


class TestMicrowaveBenchmarks:
    """Benchmark tests for Microwave Oven across English, Telugu, and Hindi."""

    def test_microwave_not_heating_english(self, pipeline):
        res = pipeline.predict("Microwave turns on plate rotates but food does not heat up", user_lang="en")
        assert res["device"] == "Microwave Oven"

    def test_microwave_not_heating_telugu(self, pipeline):
        res = pipeline.predict("మైక్రోవేవ్ ఓవెన్ లో ప్లేట్ తిరుగుతోంది కానీ ఆహారం వేడెక్కడం లేదు", user_lang="te")
        assert res["device"] == "Microwave Oven"

    def test_microwave_not_heating_hindi(self, pipeline):
        res = pipeline.predict("माइक्रोवेव में प्लेट घूम रही है पर खाना गर्म नहीं हो रहा", user_lang="hi")
        assert res["device"] == "Microwave Oven"

    def test_microwave_sparking_english(self, pipeline):
        res = pipeline.predict("Sparks and lightning flashing inside microwave cavity", user_lang="en")
        assert res["device"] == "Microwave Oven"
        assert res["severity"] in ["HIGH", "CRITICAL"]

    def test_microwave_sparking_telugu(self, pipeline):
        res = pipeline.predict("మైక్రోవేవ్ లోపల నిప్పురవ్వలు వస్తున్నాయి పెద్దగా శబ్దం వస్తోంది", user_lang="te")
        assert res["device"] == "Microwave Oven"
        assert res["severity"] in ["HIGH", "CRITICAL"]

    def test_microwave_sparking_hindi(self, pipeline):
        res = pipeline.predict("माइक्रोवेव के अंदर चिंगारियां निकल रही हैं बहुत तेज आवाज के साथ", user_lang="hi")
        assert res["device"] == "Microwave Oven"
        assert res["severity"] in ["HIGH", "CRITICAL"]


class TestLaptopBenchmarks:
    """Benchmark tests for Laptop across English, Telugu, and Hindi."""

    def test_laptop_overheating_english(self, pipeline):
        res = pipeline.predict("Laptop running extremely hot fan loud and shuts down unexpectedly", user_lang="en")
        assert res["device"] == "Laptop"

    def test_laptop_overheating_telugu(self, pipeline):
        res = pipeline.predict("ల్యాప్‌టాప్ విపరీతంగా వేడెక్కిపోతోంది ఫ్యాన్ సౌండ్ ఎక్కువై ఆగిపోతోంది", user_lang="te")
        assert res["device"] == "Laptop"

    def test_laptop_overheating_hindi(self, pipeline):
        res = pipeline.predict("लैपटॉप बहुत ज्यादा गर्म हो रहा है पंखा तेज घूमकर बंद हो जाता है", user_lang="hi")
        assert res["device"] == "Laptop"


class TestDesktopBenchmarks:
    """Benchmark tests for Desktop Computer across English, Telugu, and Hindi."""

    def test_desktop_beep_codes_english(self, pipeline):
        res = pipeline.predict("Desktop CPU turns on with beep codes but no display on monitor", user_lang="en")
        assert res["device"] == "Desktop Computer"

    def test_desktop_beep_codes_telugu(self, pipeline):
        res = pipeline.predict("కంప్యూటర్ సిపియు ఆన్ అవుతోంది కానీ మానిటర్ పై డిస్ప్లే రావడం లేదు", user_lang="te")
        assert res["device"] == "Desktop Computer"

    def test_desktop_beep_codes_hindi(self, pipeline):
        res = pipeline.predict("डेस्कटॉप सीपीयू चालू होता है बीप आवाज आती है पर मॉनिटर पर कुछ नहीं दिखता", user_lang="hi")
        assert res["device"] == "Desktop Computer"


class TestMobilePhoneBenchmarks:
    """Benchmark tests for Mobile Phone across English, Telugu, and Hindi."""

    def test_mobile_touch_cracked_english(self, pipeline):
        res = pipeline.predict("Mobile phone touch screen is cracked and unresponsive to touches", user_lang="en")
        assert res["device"] == "Mobile Phone"

    def test_mobile_touch_cracked_telugu(self, pipeline):
        res = pipeline.predict("మొబైల్ ఫోన్ స్క్రీన్ పగిలిపోయింది టచ్ అస్సలు పనిచేయడం లేదు", user_lang="te")
        assert res["device"] == "Mobile Phone"

    def test_mobile_touch_cracked_hindi(self, pipeline):
        res = pipeline.predict("मोबाइल फोन का स्क्रीन टूट गया है और टच काम नहीं कर रहा है", user_lang="hi")
        assert res["device"] == "Mobile Phone"


class TestPrinterScannerBenchmarks:
    """Benchmark tests for Printer & Scanner across English, Telugu, and Hindi."""

    def test_printer_paper_jam_english(self, pipeline):
        res = pipeline.predict("Printer paper jam in feed roller mechanism red error light on", user_lang="en")
        assert res["device"] == "Printer & Scanner"

    def test_printer_paper_jam_telugu(self, pipeline):
        res = pipeline.predict("ప్రింటర్ లో పేపర్ ఇరుక్కుపోయింది రోలర్ ముందుకు వెళ్లడం లేదు", user_lang="te")
        assert res["device"] == "Printer & Scanner"

    def test_printer_paper_jam_hindi(self, pipeline):
        res = pipeline.predict("प्रिंटर में कागज फंस गया है रोलर पेपर आगे नहीं खींच रहा", user_lang="hi")
        assert res["device"] == "Printer & Scanner"


class TestWaterPurifierGeyserBenchmarks:
    """Benchmark tests for Water Purifier & Geyser across English, Telugu, and Hindi."""

    def test_ro_no_water_english(self, pipeline):
        res = pipeline.predict("RO water purifier pump running but water not flowing tank is empty", user_lang="en")
        assert res["device"] == "Water Purifier & Geyser"

    def test_ro_no_water_telugu(self, pipeline):
        res = pipeline.predict("ఆర్వో మోటార్ తిరుగుతోంది కానీ ట్యాప్ నుండి నీరు రావడం లేదు ట్యాంక్ ఖాళీగా ఉంది", user_lang="te")
        assert res["device"] == "Water Purifier & Geyser"

    def test_ro_no_water_hindi(self, pipeline):
        res = pipeline.predict("आरओ की मोटर चल रही है लेकिन नल से पानी नहीं आ रहा टैंक खाली है", user_lang="hi")
        assert res["device"] == "Water Purifier & Geyser"

    def test_geyser_no_hot_water_english(self, pipeline):
        res = pipeline.predict("Geyser power light on but not heating water at all in bathroom", user_lang="en")
        assert res["device"] == "Water Purifier & Geyser"

    def test_geyser_no_hot_water_telugu(self, pipeline):
        res = pipeline.predict("గీజర్ లో లైట్ వెలుగుతోంది కానీ వేడి నీళ్లు రావడం లేదు చన్నీళ్లు మాత్రమే వస్తున్నాయి", user_lang="te")
        assert res["device"] == "Water Purifier & Geyser"

    def test_geyser_no_hot_water_hindi(self, pipeline):
        res = pipeline.predict("गीजर चालू है पर गर्म पानी नहीं आ रहा केवल ठंडा पानी आ रहा है", user_lang="hi")
        assert res["device"] == "Water Purifier & Geyser"


class TestBenchmarkGroundTruthCatalog:
    """Validates the full benchmark catalog structure and integrity."""

    def test_catalog_size_and_fields(self):
        benchmarks = get_all_benchmarks()
        assert len(benchmarks) >= 30
        for b in benchmarks:
            assert "id" in b
            assert "device" in b
            assert "language" in b
            assert "input_text" in b
            assert "expected_problem" in b
            assert "expected_severity" in b
            assert "expected_skills" in b
            assert len(b["expected_skills"]) > 0

    def test_language_filter_functions(self):
        en = get_benchmarks_by_language("en")
        te = get_benchmarks_by_language("te")
        hi = get_benchmarks_by_language("hi")
        assert len(en) >= 10
        assert len(te) >= 8
        assert len(hi) >= 8
