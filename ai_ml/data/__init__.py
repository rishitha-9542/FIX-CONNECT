"""
FIXCONNECT - AI Data Package
Exports taxonomy, dataset loaders, and multilingual translation dictionaries.
"""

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
from ai_ml.data.training_samples import BASE_TRAINING_RECORDS, get_all_training_samples
from ai_ml.data.dataset import ApplianceDataset, get_dataset

__all__ = [
    'DEVICE_CATEGORIES',
    'DEVICE_METADATA',
    'PROBLEM_TAXONOMY',
    'REQUIRED_SKILLS_MAPPING',
    'PROBLEM_SEVERITY',
    'POSSIBLE_CAUSES_MAP',
    'SUGGESTED_SOLUTIONS_MAP',
    'DEVICE_TRANSLATIONS',
    'PROBLEM_TRANSLATIONS',
    'SEVERITY_TRANSLATIONS',
    'UI_ACTION_TRANSLATIONS',
    'BASE_TRAINING_RECORDS',
    'get_all_training_samples',
    'ApplianceDataset',
    'get_dataset'
]
