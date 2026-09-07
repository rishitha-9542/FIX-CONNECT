"""
FIXCONNECT - Dataset Loader & Preprocessing Utility
Unifies categories, causes, solutions, multilingual glossaries,
and training samples into a clean dataset interface.
"""

import random
from typing import List, Dict, Any, Tuple
from ai_ml.data.categories import (
    DEVICE_CATEGORIES,
    DEVICE_METADATA,
    PROBLEM_TAXONOMY,
    REQUIRED_SKILLS_MAPPING,
    PROBLEM_SEVERITY
)
from ai_ml.data.causes_and_solutions import POSSIBLE_CAUSES_MAP, SUGGESTED_SOLUTIONS_MAP
from ai_ml.data.multilingual_corpus import (
    DEVICE_TRANSLATIONS,
    PROBLEM_TRANSLATIONS,
    SEVERITY_TRANSLATIONS,
    UI_ACTION_TRANSLATIONS
)
from ai_ml.data.training_samples import get_all_training_samples


class ApplianceDataset:
    """Manages training and evaluation data for local ML problem classification."""

    def __init__(self, augment: bool = True):
        self.augment = augment
        self._samples = []
        self._load_and_prepare()

    def _load_and_prepare(self):
        """Loads base samples and optionally performs synthetic augmentation."""
        base_samples = get_all_training_samples()
        self._samples = list(base_samples)

        if self.augment:
            augmented = self._generate_augmentations(base_samples)
            self._samples.extend(augmented)

    def _generate_augmentations(self, base_samples: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Generates realistic sentence variations with prefixes, brand names,
        and subtle typos to strengthen TF-IDF robustness against real-world inputs.
        """
        prefixes_en = [
            "Help, ", "Urgent: ", "My ", "Our ", "Please check, ", "Issue: ",
            "Recently ", "Since yesterday ", "Why is my ", "Facing problem: "
        ]
        prefixes_te = [
            "దయచేసి చూడండి, ", "నా ", "మా ఇంట్లో ", "నిన్నటి నుండి ", "సమస్య: "
        ]
        prefixes_hi = [
            "कृपया देखें, ", "मेरे ", "हमारे घर में ", "कल से ", "समस्या: "
        ]
        brands = [
            "LG ", "Samsung ", "Whirlpool ", "IFB ", "Godrej ", "Voltas ",
            "Sony ", "Panasonic ", "Dell ", "HP ", "Lenovo ", "Kent "
        ]

        augmented = []
        for sample in base_samples:
            text = sample['text']
            # English variations
            if any(ord(c) < 128 for c in text) and not any(ord(c) > 0x0900 for c in text):
                prefix = random.choice(prefixes_en)
                brand = random.choice(brands) if random.random() > 0.5 else ""
                new_text = f"{prefix}{brand}{text[0].lower() + text[1:] if len(text) > 1 else text}"
                new_sample = dict(sample)
                new_sample['text'] = new_text
                augmented.append(new_sample)
            # Telugu variations
            elif any(0x0C00 <= ord(c) <= 0x0C7F for c in text):
                prefix = random.choice(prefixes_te)
                new_sample = dict(sample)
                new_sample['text'] = f"{prefix}{text}"
                augmented.append(new_sample)
            # Hindi variations
            elif any(0x0900 <= ord(c) <= 0x097F for c in text):
                prefix = random.choice(prefixes_hi)
                new_sample = dict(sample)
                new_sample['text'] = f"{prefix}{text}"
                augmented.append(new_sample)

        return augmented

    def get_data(self) -> List[Dict[str, Any]]:
        """Returns all prepared training samples."""
        return self._samples

    def get_texts_and_labels(self, target: str = 'problem') -> Tuple[List[str], List[str]]:
        """
        Extracts feature texts and target labels.
        target can be 'problem', 'device', or 'severity'.
        """
        texts = [s['text'] for s in self._samples]
        if target == 'device':
            labels = [s['device'] for s in self._samples]
        elif target == 'severity':
            labels = [s['severity'] for s in self._samples]
        else:
            labels = [s['problem'] for s in self._samples]
        return texts, labels

    def get_device_categories(self) -> List[str]:
        return DEVICE_CATEGORIES

    def get_problems_for_device(self, device: str) -> List[str]:
        return PROBLEM_TAXONOMY.get(device, [])

    def get_causes(self, problem: str) -> List[str]:
        return POSSIBLE_CAUSES_MAP.get(problem, ['General wear and tear'])

    def get_solutions(self, problem: str) -> List[str]:
        return SUGGESTED_SOLUTIONS_MAP.get(problem, ['Consult verified technician for inspection'])

    def get_skills(self, problem: str) -> List[str]:
        return REQUIRED_SKILLS_MAPPING.get(problem, ['General Appliance Repair'])

    def get_severity(self, problem: str) -> str:
        return PROBLEM_SEVERITY.get(problem, 'MEDIUM')

    def get_localized_device(self, device: str, lang: str = 'en') -> str:
        return DEVICE_TRANSLATIONS.get(device, {}).get(lang, device)

    def get_localized_problem(self, problem: str, lang: str = 'en') -> str:
        return PROBLEM_TRANSLATIONS.get(problem, {}).get(lang, problem)

    def get_localized_severity(self, severity: str, lang: str = 'en') -> str:
        return SEVERITY_TRANSLATIONS.get(severity, {}).get(lang, severity)


# Global singleton helper
_DATASET_INSTANCE = None


def get_dataset(augment: bool = True) -> ApplianceDataset:
    global _DATASET_INSTANCE
    if _DATASET_INSTANCE is None:
        _DATASET_INSTANCE = ApplianceDataset(augment=augment)
    return _DATASET_INSTANCE
