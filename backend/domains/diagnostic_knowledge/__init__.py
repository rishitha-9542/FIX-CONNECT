"""
FIXCONNECT - Diagnostic Knowledge Graph & Symptom-Part Affinity Domain (Domain 51)
"""

from backend.domains.diagnostic_knowledge.models import (
    ApplianceSymptom,
    FaultDiagnosisNode,
    DiagnosticOutcomeLog,
    DiagnosticRepairTip,
)

__all__ = [
    'ApplianceSymptom',
    'FaultDiagnosisNode',
    'DiagnosticOutcomeLog',
    'DiagnosticRepairTip',
]
