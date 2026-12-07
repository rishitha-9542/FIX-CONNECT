"""
FIXCONNECT - Support Call QA Validators & Scoring Helpers
"""


class SupportQaError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def compute_weighted_qa_score(
    *,
    empathy_score: float,
    policy_score: float,
    resolution_score: float,
    empathy_weight: float = 0.3,
    policy_weight: float = 0.4,
    resolution_weight: float = 0.3,
    passing_score: float = 80.0,
) -> tuple[float, bool]:
    total = round(
        float(empathy_score) * float(empathy_weight)
        + float(policy_score) * float(policy_weight)
        + float(resolution_score) * float(resolution_weight),
        1,
    )
    return total, total >= float(passing_score)
