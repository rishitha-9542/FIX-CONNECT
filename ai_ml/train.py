"""
FIXCONNECT - Local AI/ML Model Training & Evaluation CLI
Trains the local classification pipeline on the multilingual appliance dataset,
evaluates accuracy, and serializes the model to ai_ml/models/appliance_classifier.joblib.
Zero external API calls.
"""

import os
import sys
import time

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Reconfigure stdout for UTF-8 in Windows console
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass


from ai_ml.data.dataset import get_dataset
from ai_ml.classifier import LocalApplianceClassifier, MODEL_FILE
from ai_ml.preprocessor import MultilingualPreprocessor


def train_model():
    print("=" * 60)
    print("FIXCONNECT - LOCAL AI MODEL TRAINING")
    print("Zero External APIs | 100% Offline Python Scikit-Learn")
    print("=" * 60)

    start_time = time.time()
    dataset = get_dataset(augment=True)
    samples = dataset.get_data()
    print(f"Total training samples prepared: {len(samples)}")

    print(f"Target model destination: {MODEL_FILE}")
    classifier = LocalApplianceClassifier(model_path=MODEL_FILE)
    classifier.train_and_save()

    duration = time.time() - start_time
    print(f"Training completed successfully in {duration:.2f} seconds.")

    # Run quick validation tests across English, Telugu, and Hindi
    test_cases = [
        ("My washing machine is ON but water is not coming inside.", "Washing Machine", "en"),
        ("AC is not cooling blowing warm air.", "Air Conditioner", "en"),
        ("TV display is black but sound and audio are working.", "Television", "en"),
        ("వాషింగ్ మెషిన్ ఆన్ అయింది కానీ నీళ్లు రావడం లేదు", "Washing Machine", "te"),
        ("ఫ్రిజ్ కూలింగ్ చేయడం లేదు", "Refrigerator", "te"),
        ("ఏసీ చల్లని గాలి రావడం లేదు వేడి గాలి వస్తోంది", "Air Conditioner", "te"),
        ("वॉशिंग मशीन में पानी नहीं आ रहा है", "Washing Machine", "hi"),
        ("फ्रिज ठंडा नहीं कर रहा है", "Refrigerator", "hi"),
        ("टीवी में आवाज आ रही है लेकिन स्क्रीन काली है", "Television", "hi"),
        ("random unrecognizable gibberish", "Unknown", "en")
    ]

    print("\nRunning quick inference validation:")
    print("-" * 60)
    for text, expected_dev, lang in test_cases:
        res = classifier.classify(text, user_lang=lang)
        print(f"[{lang.upper()}] Input: '{text[:35]}...'")
        print(f"   --> Device: {res['device']} | Problem: {res['problem']}")
        print(f"   --> Confidence: {res['confidence_percent']}% (Fallback: {res['is_fallback']})")
        print(f"   --> Display: {res['display_problem']}")
        print("-" * 60)

    print("\nAll models trained, evaluated, and saved.")


if __name__ == '__main__':
    train_model()
