"""
FIXCONNECT - Test Suite: Rule-Based Fallback Engine
Validates regex heuristics, device keyword detection, severity assignment,
and low-confidence threshold triggers.
"""

from ai_ml.rule_engine import RuleBasedDiagnosticEngine


def test_device_keyword_detection():
    """Tests keyword-based appliance category identification."""
    assert RuleBasedDiagnosticEngine.detect_device("my split ac is noisy") == "Air Conditioner"
    assert RuleBasedDiagnosticEngine.detect_device("washing machine vibrating") == "Washing Machine"
    assert RuleBasedDiagnosticEngine.detect_device("LG fridge not freezing") == "Refrigerator"
    assert RuleBasedDiagnosticEngine.detect_device("laptop battery swollen") == "Laptop"
    assert RuleBasedDiagnosticEngine.detect_device("microwave sparking") == "Microwave Oven"
    assert RuleBasedDiagnosticEngine.detect_device("printer paper jam") == "Printer & Scanner"
    assert RuleBasedDiagnosticEngine.detect_device("ro purifier leaking") == "Water Purifier & Geyser"


def test_rule_pattern_water_inlet():
    """Tests rule regex evaluation for water inlet issue."""
    res = RuleBasedDiagnosticEngine.evaluate("tap open but water is not coming in drum")
    assert res is not None
    assert res['problem'] == "Water Inlet Problem"
    assert res['device'] == "Washing Machine"
    assert res['confidence'] >= 0.80
    assert res['is_fallback'] is True


def test_rule_pattern_cooling_failure():
    """Tests rule regex evaluation for refrigerator cooling failure."""
    res = RuleBasedDiagnosticEngine.evaluate("fridge warm no cooling at all")
    assert res is not None
    assert res['problem'] == "No Cooling / Warm Cabin"
    assert res['device'] == "Refrigerator"
    assert res['confidence'] >= 0.80


def test_rule_pattern_microwave_sparking():
    """Tests rule regex evaluation for microwave sparking."""
    res = RuleBasedDiagnosticEngine.evaluate("sparks inside microwave cavity")
    assert res is not None
    assert res['problem'] == "Sparking / Arcing Inside Cavity"
    assert res['severity'] in ['HIGH', 'CRITICAL']
    assert res['confidence'] >= 0.90


def test_vague_device_query_fallback():
    """Tests that mentioning only a device returns low-confidence fallback."""
    res = RuleBasedDiagnosticEngine.evaluate("my washing machine has a problem")
    assert res is not None
    assert res['device'] == "Washing Machine"
    assert res['confidence'] < 0.60  # Low confidence


def test_empty_or_too_short_text_returns_none():
    """Tests that sub-threshold length returns None."""
    assert RuleBasedDiagnosticEngine.evaluate("") is None
    assert RuleBasedDiagnosticEngine.evaluate("hi") is None
    assert RuleBasedDiagnosticEngine.evaluate("a") is None
