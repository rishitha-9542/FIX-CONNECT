"""
FIXCONNECT - Spare Demand Spikes Validators & Boost Calculator
"""

import math

VALID_CONDITIONS = {'HEATWAVE', 'MONSOON_FLOOD', 'POWER_SURGE', 'FESTIVE_SURGE'}


class DemandSpikeError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def compute_boosted_buffer(base_buffer_qty: int, severity_multiplier: float) -> int:
    return max(int(base_buffer_qty), math.ceil(float(base_buffer_qty) * float(severity_multiplier)))
