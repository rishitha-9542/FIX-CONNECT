"""
FIXCONNECT - Local AI Problem Classification Model & Pipeline
Implements:
1. TF-IDF + Multinomial Logistic Regression classification pipelines
2. Confidence score calculation via predict_proba()
3. Seamless rule-based fallback when confidence is below configured threshold (default 60%)
4. Multi-target extraction: Device, Problem, Severity, Required Skills, Causes, and DIY Checks
5. 100% offline, local execution with in-memory caching
6. Zero external AI APIs.
"""

import os
import joblib
from typing import Dict, Any, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from ai_ml.preprocessor import MultilingualPreprocessor
from ai_ml.multilingual_nlp import MultilingualNLPEngine
from ai_ml.rule_engine import RuleBasedDiagnosticEngine
from ai_ml.explainer import DiagnosticExplainer
from ai_ml.data.dataset import get_dataset
from ai_ml.data.categories import PROBLEM_SEVERITY, REQUIRED_SKILLS_MAPPING, PROBLEM_TAXONOMY, DEVICE_CATEGORIES
from ai_ml.data.causes_and_solutions import POSSIBLE_CAUSES_MAP, SUGGESTED_SOLUTIONS_MAP
from ai_ml.data.multilingual_corpus import (
    DEVICE_TRANSLATIONS,
    PROBLEM_TRANSLATIONS,
    SEVERITY_TRANSLATIONS,
    UI_ACTION_TRANSLATIONS
)

MODEL_DIR = os.path.join(os.path.dirname(__file__), 'models')
MODEL_FILE = os.path.join(MODEL_DIR, 'appliance_classifier.joblib')
CONFIDENCE_THRESHOLD = 0.60  # 60% confidence threshold


class LocalApplianceClassifier:
    """Production local ML classifier for appliance problem diagnosis."""

    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path or MODEL_FILE
        self.problem_pipeline: Optional[Pipeline] = None
        self.device_pipeline: Optional[Pipeline] = None
        self.is_loaded = False
        self._initialize()

    def _initialize(self):
        """Loads serialized model or trains in-memory if model file not found."""
        if os.path.exists(self.model_path):
            try:
                saved = joblib.load(self.model_path)
                self.problem_pipeline = saved.get('problem_pipeline')
                self.device_pipeline = saved.get('device_pipeline')
                self.is_loaded = True
                return
            except Exception as e:
                print(f"Failed to load cached model from {self.model_path}: {e}. Retraining...")

        self.train_and_save()

    def train_and_save(self):
        """Trains ML pipelines on the comprehensive dataset and saves to disk."""
        dataset = get_dataset(augment=True)
        texts, problem_labels = dataset.get_texts_and_labels(target='problem')
        _, device_labels = dataset.get_texts_and_labels(target='device')

        # Preprocess texts
        processed_texts = [
            MultilingualPreprocessor.preprocess_pipeline(MultilingualNLPEngine.enrich_query_tokens(t))
            for t in texts
        ]

        # 1. Problem Pipeline
        self.problem_pipeline = Pipeline([
            ('tfidf', TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
            ('clf', LogisticRegression(max_iter=1000, C=2.0, class_weight='balanced', random_state=42))
        ])
        self.problem_pipeline.fit(processed_texts, problem_labels)

        # 2. Device Pipeline
        self.device_pipeline = Pipeline([
            ('tfidf', TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
            ('clf', LogisticRegression(max_iter=1000, C=2.0, class_weight='balanced', random_state=42))
        ])
        self.device_pipeline.fit(processed_texts, device_labels)

        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        try:
            joblib.dump({
                'problem_pipeline': self.problem_pipeline,
                'device_pipeline': self.device_pipeline
            }, self.model_path)
        except Exception as e:
            print(f"Warning: Could not save model to {self.model_path}: {e}")

        self.is_loaded = True

    def classify(
        self,
        text: str,
        user_lang: Optional[str] = None,
        device_hint: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Classifies problem description text into device, problem, severity, and skills.
        Employs calibrated ML confidence and falls back to rule engine if below threshold.
        """
        if not text or not text.strip():
            return self._empty_result(user_lang or 'en')

        # Detect input language if not explicitly provided
        detected_lang = MultilingualPreprocessor.detect_language(text)
        lang = user_lang or detected_lang

        # Preprocess input text
        enriched_text = MultilingualNLPEngine.enrich_query_tokens(text)
        processed = MultilingualPreprocessor.preprocess_pipeline(enriched_text)

        # Predict with ML if loaded
        ml_problem = None
        ml_device = None
        ml_confidence = 0.0

        if self.is_loaded and self.problem_pipeline and processed:
            try:
                # Predict Problem & Confidence
                prob_classes = self.problem_pipeline.classes_
                prob_probs = self.problem_pipeline.predict_proba([processed])[0]
                top_idx = int(np.argmax(prob_probs))
                ml_problem = prob_classes[top_idx]
                ml_confidence = float(prob_probs[top_idx])

                # Predict Device
                dev_classes = self.device_pipeline.classes_
                dev_probs = self.device_pipeline.predict_proba([processed])[0]
                top_dev_idx = int(np.argmax(dev_probs))
                ml_device = dev_classes[top_dev_idx]
            except Exception:
                ml_confidence = 0.0

        # Override device if user explicitly supplied device hint
        if device_hint:
            ml_device = device_hint

        # Evaluate Rule-Based Fallback Engine
        rule_result = RuleBasedDiagnosticEngine.evaluate(text)

        # Check if text explicitly mentions a known device
        explicit_device = device_hint or RuleBasedDiagnosticEngine.detect_device(text)

        # Decision Matrix:
        # If ML confidence is above threshold (>= 60%), use ML
        # Otherwise, if rule engine found a match, use rule engine
        # If both are low, return low confidence warning
        chosen_device = explicit_device or ml_device or (rule_result['device'] if rule_result else 'Other Electronics')
        chosen_problem = ml_problem
        chosen_confidence = ml_confidence
        is_fallback = False

        # If an explicit device was mentioned and ML problem doesn't belong to it, align with rule engine
        if explicit_device and explicit_device in PROBLEM_TAXONOMY:
            dev_probs = PROBLEM_TAXONOMY[explicit_device]
            if chosen_problem not in dev_probs:
                if rule_result and rule_result.get('problem') in dev_probs:
                    chosen_problem = rule_result['problem']
                    chosen_confidence = rule_result['confidence']
                    is_fallback = True

        if ml_confidence < CONFIDENCE_THRESHOLD:
            if rule_result and rule_result['confidence'] > ml_confidence:
                chosen_device = explicit_device or rule_result['device']
                chosen_problem = rule_result['problem']
                chosen_confidence = rule_result['confidence']
                is_fallback = True
            elif not chosen_problem:
                chosen_problem = 'General Operational Fault'
                chosen_confidence = 0.40
                is_fallback = True

        # Clamp confidence realistically between 0.35 and 0.96 (never falsely claim 100%)
        chosen_confidence = round(min(0.96, max(0.35, chosen_confidence)), 2)
        is_low_confidence = chosen_confidence < CONFIDENCE_THRESHOLD

        # Extract domain knowledge
        severity = PROBLEM_SEVERITY.get(chosen_problem, 'MEDIUM')
        required_skills = REQUIRED_SKILLS_MAPPING.get(chosen_problem, [f'{chosen_device} Repair'])
        possible_causes = POSSIBLE_CAUSES_MAP.get(chosen_problem, ['General mechanical wear'])
        suggested_solutions = SUGGESTED_SOLUTIONS_MAP.get(chosen_problem, ['Consult authorized technician for safety'])

        # Generate Explainable Rationale
        explanation = DiagnosticExplainer.generate_explanation(
            text=text,
            problem=chosen_problem,
            device=chosen_device,
            confidence=chosen_confidence,
            lang=lang
        )

        # Multilingual display values
        display_device = DEVICE_TRANSLATIONS.get(chosen_device, {}).get(lang, chosen_device)
        display_problem = PROBLEM_TRANSLATIONS.get(chosen_problem, {}).get(lang, chosen_problem)
        display_severity = SEVERITY_TRANSLATIONS.get(severity, {}).get(lang, severity)
        confidence_percent = int(chosen_confidence * 100)

        confidence_status = (
            UI_ACTION_TRANSLATIONS['confidence_low_warning'][lang]
            if is_low_confidence
            else f"AI Confidence: {confidence_percent}%"
        )

        return {
            'input_text': text,
            'detected_language': detected_lang,
            'device': chosen_device,
            'problem': chosen_problem,
            'display_device': display_device,
            'display_problem': display_problem,
            'display_severity': display_severity,
            'severity': severity,
            'confidence': chosen_confidence,
            'confidence_percent': confidence_percent,
            'is_low_confidence': is_low_confidence,
            'confidence_status': confidence_status,
            'is_fallback': is_fallback,
            'required_skills': required_skills,
            'possible_causes': possible_causes,
            'suggested_solutions': suggested_solutions,
            'explanation': explanation,
            'recommended_action': UI_ACTION_TRANSLATIONS['technician_recommended'][lang],
            'still_not_solved_prompt': UI_ACTION_TRANSLATIONS['problem_solved_question'][lang],
            'find_technician_label': UI_ACTION_TRANSLATIONS['find_technician'][lang]
        }

    def _empty_result(self, lang: str) -> Dict[str, Any]:
        return {
            'input_text': '',
            'detected_language': lang,
            'device': 'Unknown',
            'problem': 'No symptom description entered',
            'display_device': 'Unknown',
            'display_problem': 'No symptom description entered',
            'display_severity': 'LOW',
            'severity': 'LOW',
            'confidence': 0.0,
            'confidence_percent': 0,
            'is_low_confidence': True,
            'confidence_status': UI_ACTION_TRANSLATIONS['confidence_low_warning'].get(lang, 'AI confidence is low.'),
            'is_fallback': True,
            'required_skills': ['Appliance Inspection'],
            'possible_causes': ['Please enter symptoms describing the problem.'],
            'suggested_solutions': ['Provide more details regarding how the appliance behaves.'],
            'explanation': 'No input was provided to analyze.',
            'recommended_action': UI_ACTION_TRANSLATIONS['technician_recommended'].get(lang, 'Technician inspection recommended.')
        }

    predict = classify


# Singleton Classifier Instance
_CLASSIFIER_INSTANCE = None


def get_classifier() -> LocalApplianceClassifier:
    """Returns singleton cached instance of LocalApplianceClassifier."""
    global _CLASSIFIER_INSTANCE
    if _CLASSIFIER_INSTANCE is None:
        _CLASSIFIER_INSTANCE = LocalApplianceClassifier()
    return _CLASSIFIER_INSTANCE
