"""
FIXCONNECT - Dispatch SLA Heatmap Validators
"""


class DispatchHeatmapError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def classify_breach_level(avg_mins, target_mins):
    if avg_mins > target_mins * 1.25:
        return 'RED'
    if avg_mins > target_mins:
        return 'AMBER'
    return 'GREEN'
