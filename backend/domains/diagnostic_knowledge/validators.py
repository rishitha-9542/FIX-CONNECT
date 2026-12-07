"""
FIXCONNECT - Diagnostic Knowledge Validators
"""


class DiagnosticKnowledgeError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_hypothesis_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise DiagnosticKnowledgeError("JSON body required", 400)
    root = str(payload.get('root_cause', '')).strip()
    sku = str(payload.get('recommended_part_sku', '')).upper().strip()
    if len(root) < 4 or len(sku) < 3:
        raise DiagnosticKnowledgeError("root_cause and recommended_part_sku are required", 400)
    try:
        sym_id = int(payload.get('symptom_id', 0))
        mins = int(payload.get('estimated_labor_mins', 45))
        prior = float(payload.get('confidence_prior', 0.75))
    except (TypeError, ValueError) as exc:
        raise DiagnosticKnowledgeError("symptom_id, estimated_labor_mins, and confidence_prior must be numeric", 400) from exc
    if sym_id <= 0 or mins <= 0 or not (0.05 <= prior <= 0.99):
        raise DiagnosticKnowledgeError("Invalid hypothesis parameters", 422)
    return {
        'fault_code': str(payload.get('fault_code', '')).upper().strip(),
        'symptom_id': sym_id,
        'root_cause': root[:160],
        'recommended_part_sku': sku[:40],
        'estimated_labor_mins': mins,
        'confidence_prior': round(prior, 3),
    }
